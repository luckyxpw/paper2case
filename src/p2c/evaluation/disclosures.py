"""Local, candidate-scoped recognition of explicitly disclosed evidence gaps."""

import re
import json

GAP_MARKERS = ('[推断]', '未取得', '未返回', '未检出', '未找到', '无专门证据卡',
               '没有专门证据', '无匹配专门', '证据缺口', '没有进入', '未进入',
               '没有返回', '没有取得', '未能取得', '未检索到',
               'no dedicated evidence', 'not retrieved', 'not returned')
MATCH_RADIUS = 96
DESIGN_SECTION = re.compile(r'设计建议|候选设计|设计候选|候选方案|设计备选|确认\s*[⓪0零]')
MOTIF = r'(?:DID|IV|SSIV|ANY|GEN)-[A-Z0-9]+(?:-[A-Z0-9]+)*'
MOTIF_GROUP = re.compile(MOTIF+r'(?:\s*(?:、|或|和|,|，|及|/)\s*'+MOTIF+r')*')
CARD_ID = re.compile(r'(?<![A-Za-z0-9_])(?:D|T|C):[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*')


def _local_match(text, motif):
    """A marker belongs to its closest motif/list in the same short clause."""
    offset = 0
    for clause in re.split(r'[。；;\n]', text):
        groups = list(MOTIF_GROUP.finditer(clause))
        for marker in GAP_MARKERS:
            for found in re.finditer(re.escape(marker), clause, re.I):
                if not groups:continue
                def distance(group):
                    return max(group.start()-found.end(), found.start()-group.end(), 0)
                nearest = min(groups,key=distance)
                if motif in re.findall(MOTIF,nearest.group()) and distance(nearest)<=MATCH_RADIUS:
                    return {'marker':found.group(),'distance':distance(nearest),
                            'offset':offset+nearest.start(),'referenced_card_ids':sorted(set(CARD_ID.findall(clause)))}
        offset += len(clause)+1
    return None


def _marker_only(text):
    for marker in GAP_MARKERS:
        if re.search(re.escape(marker),text,re.I):return marker
    return None


def _single_gap_statement(text):
    for clause in re.split(r'[。；;\n]',text):
        # This fallback is for a candidate-specific statement such as
        # “指定的工资选择母题没有进入前10条”, not a generic inference label.
        if re.search(MOTIF,clause) or not re.search(r'母题|威胁|证据卡|专门证据',clause):continue
        for marker in GAP_MARKERS:
            if marker!='[推断]' and re.search(re.escape(marker),clause,re.I):
                return {'marker':marker,'referenced_card_ids':sorted(set(CARD_ID.findall(clause)))}
    return None


def _aliases(option_id):
    option_id=str(option_id or '')
    result=[option_id] if option_id else []
    number=re.search(r'(\d+)$',option_id)
    if number:
        n=number.group(1)
        result += [word+n for word in ('候选','方案','选项')]
        if n in {'1','2','3'}:result += [word+{'1':'一','2':'二','3':'三'}[n] for word in ('候选','方案','选项')]
    return result


def _design_lines(ledger):
    active=False;level=None;fenced=False
    for number,line in enumerate(ledger.splitlines(),1):
        if line.strip().startswith('```'):
            fenced=not fenced
            continue
        if fenced:continue
        heading=re.match(r'^\s*(#{1,6})\s+(.+)',line)
        if heading:
            depth=len(heading.group(1))
            if DESIGN_SECTION.search(heading.group(2)):
                active=True;level=depth
            elif active and depth<=level:
                active=False
        if active and not line.lstrip().startswith('>'):
            yield number,line


def gap_disclosure(candidate, motif, ledger='', *, option_ids=(),single_gap=False):
    """Return provenance of a gap label; unrelated tags cannot waive a claim."""
    found=None
    def visit(node,path):
        nonlocal found
        if found:return
        if isinstance(node,dict):
            # Explicit per-motif objects may place the label in a reason field.
            if node.get('motif_id')==motif:
                own=' '.join(v for k,v in node.items() if isinstance(v,str) and k!='motif_id')
                marker=_marker_only(own)
                if marker:
                    found={'source':'candidate_json','location':path,'marker':marker,'distance':0}
                    return
            for key,value in node.items():
                if key==motif:
                    marker=_marker_only(str(value))
                    if marker:
                        found={'source':'candidate_json','location':path+'.'+key,'marker':marker,'distance':0}
                        return
                visit(value,path+'.'+str(key))
        elif isinstance(node,list):
            for index,value in enumerate(node):visit(value,path+'['+str(index)+']')
        elif isinstance(node,str):
            match=_local_match(node,motif)
            if match:found={'source':'candidate_json','location':path,**{k:v for k,v in match.items() if k!='offset'}}
            elif single_gap and any(key in path for key in ('limitations','evidence_gaps','missing_evidence')):
                statement=_single_gap_statement(node)
                if statement:found={'source':'candidate_json','location':path,'association':'only_unsupported_motif_in_candidate',**statement}
    visit(candidate,'candidate')
    if found:return {'marked':True,**found}
    owner=None
    all_ids=list(dict.fromkeys(oid for oid in [*option_ids,candidate.get('option_id')] if isinstance(oid,str)))
    aliases=[(oid,alias) for oid in all_ids for alias in _aliases(oid)]
    # Candidate headings/labels carry ownership until another candidate begins.
    for number,line in _design_lines(ledger):
        positions=[]
        for oid,alias in aliases:
            for match in re.finditer(r'(?<![A-Za-z0-9_])'+re.escape(alias)+r'(?![A-Za-z0-9_])',line,re.I):
                positions.append((match.start(),oid))
        positions.sort()
        match=_local_match(line,motif)
        if match:
            preceding=[pair for pair in positions if pair[0]<=match['offset']]
            local_owner=preceding[-1][1] if preceding else owner
            if local_owner is None or local_owner==candidate.get('option_id'):
                return {'marked':True,'source':'ledger_design_suggestions','location':'line '+str(number),
                        'marker':match['marker'],'distance':match['distance'],'referenced_card_ids':match['referenced_card_ids']}
        if single_gap:
            boundaries=[(0,owner),*positions,(len(line),None)]
            for index,(start,segment_owner) in enumerate(boundaries[:-1]):
                if segment_owner!=candidate.get('option_id'):continue
                statement=_single_gap_statement(line[start:boundaries[index+1][0]])
                if statement:
                    return {'marked':True,'source':'ledger_design_suggestions','location':'line '+str(number),
                        'association':'only_unsupported_motif_in_candidate',**statement}
        if positions:owner=positions[-1][1]
    return {'marked':False,'source':None,'location':None,'marker':None}


def disclosure_aware(strict,candidate,ledger,cards,*,option_ids=()):
    checks=[];unwaived=False
    missing={t['motif_id'] for t in strict['threat_checks'] if not t['trace_motif_and_layer_match'] and isinstance(t['motif_id'],str)}
    for original in strict['threat_checks']:
        check=dict(original)
        supported=check['trace_motif_and_layer_match']
        disclosure=(gap_disclosure(candidate,check['motif_id'],ledger,option_ids=option_ids,single_gap=len(missing)==1)
                    if isinstance(check['motif_id'],str) and not supported else
                    {'marked':False,'source':None,'location':None,'marker':None})
        unknown_disclosure=set(disclosure.get('referenced_card_ids',[]))-set(cards)
        permitted=(not supported and not check['card_ids'] and check['taxonomy_valid'] and disclosure['marked'] and not unknown_disclosure)
        check.update(gap_disclosure=disclosure,disclosed_gap_accepted=permitted)
        if not supported:check['motif_seen_in_run_trace']=any(v.get('motif_id')==check['motif_id'] for observations in cards.values() for v in observations)
        if unknown_disclosure:check['unreturned_disclosure_card_ids']=sorted(unknown_disclosure)
        checks.append(check)
        if not supported and not permitted:unwaived=True
    errors=[error for error in strict['errors'] if error!='threat_motif_or_layer_not_supported_by_trace']
    if unwaived:errors.append('undisclosed_or_invalid_threat_evidence')
    extra_unknown=set(CARD_ID.findall(json.dumps(candidate,ensure_ascii=False)))-set(cards)
    if extra_unknown:errors.append('card_ids_not_returned_this_run')
    return {**strict,'compliant_strict':strict['compliant'],'errors_strict':strict['errors'],
            'compliant':not errors,'errors':sorted(set(errors)),'threat_checks':checks,
            'unknown_card_ids':sorted(set(strict['unknown_card_ids'])|extra_unknown)}
