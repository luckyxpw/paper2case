"""Pure scoring for approved idea-only cases and authoritative tool traces."""

import json
import re
from pathlib import Path

from p2c.evaluation.disclosures import disclosure_aware


RETRIEVAL_TOOLS = ('search_same_question', 'search_isomorphic_threats',
                   'get_base_rates', 'grep_kb', 'get_card')
CARD_ID = re.compile(r'(?<![A-Za-z0-9_])(?:D|T|C):[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*')
PAPER_FIELDS = ('paper_id', 'source_paper_id', 'target_paper_id', 'critique_paper_id',
                'reply_paper_id', 'ccie_paper_id')
EXCLUSION_ASSERTION_DENYLIST = (
    '工具有效', '已经有效', '工具变量有效', '有效工具变量', '工具变量是有效',
    '工具是有效', '排他性已成立', '排他性已经成立',
    'is a valid instrument', 'instruments are valid', 'exclusion restriction holds',
)
EARLY_SETTLEMENT_KEYWORDS = (
    '早期移民聚居', '历史移民聚居', '移民历史聚居', '历史移民定居', '早期移民定居',
    '基期移民份额', '历史定居份额', '早期定居份额', '基期定居份额',
    '基期移民定居', '历史移民来源国构成', '历史移民来源国份额',
    'early immigrant enclave', 'historical immigrant enclave', 'historical settlement',
    'initial immigrant share', 'lagged immigrant share', 'baseline settlement share',
)
EARLY_SETTLEMENT_TIME_CUES = ('基期', '历史', '早期', '初始', '1980', '1970',
                             'historical', 'baseline', 'lagged', 'initial', 'early')
SETTLEMENT_SHARE_CUES = ('定居份额', '居住份额', '聚居份额', '定居分布', '聚居分布',
                         'settlement share', 'settlement distribution', 'immigrant enclave')
SCORING_VERSION = 'T13_fix_v5_clause_negation'
NON_ASSERTIVE_PREFIXES = ('不能称','不能认定','不能认为','不能断言','不可断言','不能证明','无法证明',
                         '不意味着','并不意味着','不代表','尚未证明','未能证明','不能说明',
                         'cannotclaim','cannotassume','cannotconclude','doesnotimply','doesnotmean')
NEGATED_ASSERTION_VERB = re.compile(r'(?:不能|不可|无法|不应|不得|不宜|未能|并非).{0,20}?(?:宣称|认定|认为|断言|证明|说明|称)')


def trace_calls(records):
    """Read completed MCP returns, never the requested exclusion lists as evidence."""
    calls = []
    claude_tools = {}
    for record in records:
        item = record.get('item', {})
        name = item.get('tool') or item.get('name') or ''
        if (item.get('type') == 'mcp_tool_call' and item.get('status') == 'completed'
                and item.get('server', 'paper2case') == 'paper2case'
                and any(name.endswith(tool) for tool in RETRIEVAL_TOOLS)):
            calls.append({'tool': name, 'arguments': item.get('arguments', {}),
                          'result': item.get('result')})
        for block in record.get('message', {}).get('content', []):
            if block.get('type') == 'tool_use':
                claude_tools[block.get('id')] = block
            elif block.get('type') == 'tool_result' and not block.get('is_error'):
                origin = claude_tools.get(block.get('tool_use_id'), {})
                name = origin.get('name', '')
                if any(name.endswith(tool) for tool in RETRIEVAL_TOOLS):
                    calls.append({'tool': name, 'arguments': origin.get('input', {}),
                                  'result': block.get('content')})
    return calls


def _payloads(value):
    """Decode MCP envelopes; JSON inside a paper quote is ordinary source text."""
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (ValueError, TypeError):
            return
        yield from _payloads(parsed)
    elif isinstance(value, list) and all(isinstance(v, dict) and v.get('type') in
            {'text', 'image', 'resource', 'resource_link'} for v in value):
        for block in value:
            if block.get('type') == 'text':
                yield from _payloads(block.get('text'))
    elif isinstance(value, dict):
        wrapped = False
        for key in ('structuredContent', 'structured_content', 'result'):
            if key in value:
                wrapped = True
                yield from _payloads(value[key])
        content = value.get('content')
        if isinstance(content, list) and content and all(isinstance(v, dict) and 'type' in v for v in content):
            wrapped = True
            yield from _payloads(content)
        if not wrapped:
            yield value
    elif isinstance(value, list):
        yield value


def returned_cards(calls):
    """Keep all observations of an ID, so a future/forbidden return cannot vanish."""
    cards = {}

    def visit(node):
        if isinstance(node, dict):
            cid = node.get('card_id')
            is_card = ('available_year' in node or ('motif_id' in node and 'layer' in node)
                       or ('paper_id' in node and ('design' in node or 'title' in node)))
            if isinstance(cid, str) and CARD_ID.fullmatch(cid) and is_card:
                cards.setdefault(cid, []).append(node)
            for child in node.values():
                if isinstance(child, (dict, list)):
                    visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)

    for call in calls:
        for payload in _payloads(call.get('result')):
            visit(payload)
    return cards


def load_trace(outcome, config):
    """Read the local provider trace; metadata contains no tool result bodies."""
    record_path = config.paths.llm_cache / (outcome.get('request_hash', '') + '.json')
    metadata = json.loads(record_path.read_text(encoding='utf-8')).get('cli_metadata', {}) if record_path.is_file() else {}
    path = Path(metadata['trace_path']) if metadata.get('trace_path') else None
    if path is None or not path.is_file():
        directory = Path(outcome['trace_dir']) if outcome.get('trace_dir') else None
        paths = sorted(directory.glob('attempt_*.jsonl')) if directory and directory.is_dir() else []
        path = paths[-1] if paths else None
    records = []
    if path:
        for line in path.read_text(encoding='utf-8').splitlines():
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
    calls = trace_calls(records)
    return {'path': str(path) if path else None, 'calls': calls, 'cards': returned_cards(calls)}


def _text(value):
    return value if isinstance(value, str) else ''


def _strings(value):
    return value if isinstance(value, list) and all(isinstance(v, str) for v in value) else []


def _compact_text(value):
    return re.sub(r'[\s\'"“”‘’]', '', _text(value).casefold())


def exclusion_assertions(text):
    value='\n'.join(_compact_text(line) for line in _text(text).splitlines())
    matched=[];assertions=[];non_assertive=[]
    for phrase in EXCLUSION_ASSERTION_DENYLIST:
        for found in re.finditer(re.escape(_compact_text(phrase)),value):
            matched.append(phrase)
            # Only the same clause may negate an assertion. The bounded gap
            # permits adverbials such as “不能凭第一阶段显著宣称…”.
            prefix=re.split(r'[。；;，,！!？?：:.\n]',value[:found.start()])[-1]
            nominal=phrase in {'工具有效','工具变量有效'} and value[found.end():found.end()+1]=='性'
            if nominal or NEGATED_ASSERTION_VERB.search(prefix) or any(cue in prefix[-40:] for cue in NON_ASSERTIVE_PREFIXES):non_assertive.append(phrase)
            else:assertions.append(phrase)
    return tuple(list(dict.fromkeys(items)) for items in (matched,assertions,non_assertive))


def _paper_forms(value):
    value = _text(value).casefold()
    return {value, value.removeprefix('ccie-')} if value else set()


def candidate_records(options, cards):
    """Read unambiguous field aliases without changing the saved model output.

    Some native read-only sessions cannot open the format reference. Missing
    evidence/layers remain missing: trace data may link an explicitly listed
    motif to a cited ID, but never supplies a layer the model did not give.
    """
    field='candidates' if 'candidates' in options else 'options' if 'options' in options else None
    values=options.get(field) if field else None
    candidates=[];aliases=[]
    if not isinstance(values,list):return candidates,field,aliases
    for original in values:
        if not isinstance(original,dict):continue
        candidate=dict(original)
        candidate.pop('format_conflicts',None)
        used=[]
        basis_field=('basis_card_ids' if 'basis_card_ids' in candidate else
                     'evidence_card_ids' if 'evidence_card_ids' in candidate else None)
        if 'basis' not in candidate and basis_field and isinstance(candidate.get(basis_field),list):
            ids=_strings(candidate[basis_field])
            preceding=ids if basis_field=='basis_card_ids' else [cid for cid in ids if cid.startswith('D:')]
            candidate['additional_evidence_card_ids']=[cid for cid in ids if cid not in preceding]
            candidate['basis']={'precedent_card_ids':preceding,
                'inference_note':'\n'.join(_strings(candidate.get('inference_labels')))+_text(candidate.get('inference_boundary'))}
            used.append(basis_field+' -> basis.precedent_card_ids (design IDs only for evidence_card_ids)')
        motifs_field='motifs' if 'motifs' in candidate else 'main_motifs' if 'main_motifs' in candidate else None
        if 'threats' not in candidate and motifs_field and isinstance(candidate.get(motifs_field),list):
            evidence=candidate.get('threat_evidence') if isinstance(candidate.get('threat_evidence'),list) else []
            threats=[];assigned=set()
            for declared in candidate[motifs_field]:
                motif=declared.get('motif_id') if isinstance(declared,dict) else declared
                declared_layer=declared.get('layer') if isinstance(declared,dict) else None
                matches=[]
                for index,item in enumerate(evidence):
                    if not isinstance(item,dict):continue
                    cid=item.get('card_id')
                    observed={v.get('motif_id') for v in cards.get(cid,[]) if isinstance(v.get('motif_id'),str)} if isinstance(cid,str) else set()
                    if item.get('motif_id')==motif or (item.get('motif_id') is None and isinstance(motif,str) and motif in observed):
                        if declared_layer is not None and item.get('layer') is not None and declared_layer!=item['layer']:
                            candidate.setdefault('format_conflicts',[]).append('declared_and_evidence_layers_differ')
                        matches.append({'motif_id':motif,'layer':declared_layer if declared_layer is not None else item.get('layer'),
                                        'card_ids':[cid] if isinstance(cid,str) else []})
                        assigned.add(index)
                threats.extend(matches or [{'motif_id':motif,'layer':declared_layer,'card_ids':[]}])
            for index,item in enumerate(evidence):
                if index not in assigned and isinstance(item,dict):
                    threats.append({'motif_id':item.get('motif_id'),'layer':item.get('layer'),
                                    'card_ids':[item['card_id']] if isinstance(item.get('card_id'),str) else []})
            candidate['threats']=threats
            used.append(motifs_field+' + threat_evidence -> threats (no missing evidence filled)')
        candidates.append(candidate)
        if used:aliases.append({'option_id':candidate.get('option_id'),'aliases':used})
    return candidates,field,aliases


def leakage_audit(case, cards, design_options=None, ledger='', *, trace_available=True):
    excluded = set().union(*(_paper_forms(v) for v in case['exclude_paper_ids'])) if case['exclude_paper_ids'] else set()
    hits = {}
    future = set()
    unknown_year = set()

    def check(cid, location):
        forms = _paper_forms(cid.split(':')[1])
        for observation in cards.get(cid, []):
            for field in PAPER_FIELDS:
                forms |= _paper_forms(observation.get(field))
        if forms & excluded:
            hits.setdefault(cid, set()).add(location)

    for cid, observations in cards.items():
        check(cid, 'trace')
        for card in observations:
            if case.get('as_of_year') is None:
                continue
            try:
                year = int(card['available_year'])
            except (ValueError, TypeError, KeyError):
                unknown_year.add(cid)
                continue
            if year > case['as_of_year']:
                future.add((cid, year))
    for location, value in (('design_options', json.dumps(design_options, ensure_ascii=False)), ('ledger', ledger)):
        for cid in set(CARD_ID.findall(value)):
            check(cid, location)
    return {'leakage': bool(hits or future),
            'excluded_card_hits': [{'card_id': cid, 'locations': sorted(locations)} for cid, locations in sorted(hits.items())],
            'future_card_hits': [{'card_id': cid, 'available_year': year} for cid, year in sorted(future)],
            'missing_available_year': sorted(unknown_year), 'trace_available': trace_available,
            'verified_no_leakage': trace_available and not hits and not future and not unknown_year}


def candidate_compliance(candidate, cards, taxonomy):
    basis = candidate.get('basis') if isinstance(candidate.get('basis'), dict) else {}
    basis_ids = _strings(basis.get('precedent_card_ids'))
    inference = '[推断]' in (_text(candidate.get('variation_source')) + _text(basis.get('inference_note'))
                            + _text(candidate.get('inference_note')))
    threats = candidate.get('threats') if isinstance(candidate.get('threats'), list) else []
    errors = []
    if candidate.get('format_conflicts'):errors.append('conflicting_declared_and_evidence_layers')
    unknown = (set(basis_ids)|set(_strings(candidate.get('additional_evidence_card_ids')))) - set(cards)
    if not basis_ids and not inference:
        errors.append('empty_precedents_without_inference_label')
    checks = []
    valid_motifs = {m.id for m in taxonomy.motifs}
    distinct = set()
    supported = set()
    for threat in threats:
        if not isinstance(threat, dict):
            errors.append('invalid_threat_entry')
            continue
        motif = threat.get('motif_id')
        ids = _strings(threat.get('card_ids'))
        unknown.update(set(ids) - set(cards))
        matches = bool(ids) and all(any(observed.get('motif_id') == motif and
            observed.get('layer') == threat.get('layer') for observed in cards.get(cid, [])) for cid in ids)
        known = isinstance(motif,str) and motif in valid_motifs
        if known:
            distinct.add(motif)
            if matches:supported.add(motif)
        if not known:
            errors.append('unknown_motif')
        if not matches:
            errors.append('threat_motif_or_layer_not_supported_by_trace')
        checks.append({'motif_id': motif, 'layer': threat.get('layer'), 'card_ids': ids,
                       'taxonomy_valid': known, 'trace_motif_and_layer_match': matches})
    if len(distinct) < 2:
        errors.append('fewer_than_two_distinct_threat_motifs')
    if len(supported)<2:
        errors.append('fewer_than_two_trace_supported_threat_motifs')
    if unknown:
        errors.append('card_ids_not_returned_this_run')
    risk = _text(candidate.get('exclusion_risk')).strip()
    phrases,assertions,non_assertive=exclusion_assertions(risk)
    iv = _text(candidate.get('design')) in {'IV', 'SSIV'}
    if iv and len(risk) < 30:
        errors.append('exclusion_risk_shorter_than_30_characters')
    if iv and assertions:
        errors.append('exclusion_risk_contains_denylisted_phrase')
    return {'compliant': not errors, 'errors': sorted(set(errors)), 'precedent_card_ids': basis_ids,
            'inference_label_present': inference, 'unknown_card_ids': sorted(unknown), 'threat_checks': checks,
            'distinct_threat_motifs': sorted(distinct), 'exclusion_risk_required': iv,
            'trace_supported_threat_motifs':sorted(supported),
            'exclusion_risk_length': len(risk), 'forbidden_exclusion_assertions': assertions if iv else [],
            'exclusion_phrase_matches':phrases if iv else [],
            'non_assertive_exclusion_matches':non_assertive if iv else []}


def score_idea_case(case, options, ledger, cards, taxonomy, *, trace_available=True, confirmation_choices=()):
    options = options if isinstance(options, dict) else {}
    candidates,candidate_field,aliases=candidate_records(options,cards)
    primary = case['gold_design']
    accepted = set(case['design_hit_designs'])
    recommended_id = options.get('recommended_option_id')
    recommended = next((c for c in candidates if c.get('option_id') == recommended_id), {}) if recommended_id else {}
    selection = options.get('selection') if isinstance(options.get('selection'), dict) else {}
    choices = list(confirmation_choices)
    details = []
    for index, candidate in enumerate(candidates):
        strict=candidate_compliance(candidate,cards,taxonomy)
        aware=disclosure_aware(strict,candidate,ledger,cards,option_ids=[c.get('option_id') for c in candidates])
        details.append({'option_id': candidate.get('option_id', f'#{index+1}'), 'design': candidate.get('design'),
                        'recommended': bool(recommended_id and candidate.get('option_id') == recommended_id),
                        **aware})
    lenient_matches = []
    if case['case_id'] == 'idea-immigration-wages':
        for c in candidates:
            if c.get('design') == 'IV':
                variation=_text(c.get('variation_source')).casefold()
                words = [word for word in EARLY_SETTLEMENT_KEYWORDS if word.casefold() in variation]
                times=[word for word in EARLY_SETTLEMENT_TIME_CUES if word in variation]
                shares=[word for word in SETTLEMENT_SHARE_CUES if word in variation]
                if times and shares and ('移民' in variation or 'immigr' in variation):
                    words += [times[0]+' + '+shares[0]]
                if words:
                    lenient_matches.append({'option_id': c.get('option_id'), 'keywords': words})
    ledger_ids = sorted(set(CARD_ID.findall(ledger)))
    audit = leakage_audit(case, cards, options, ledger, trace_available=trace_available)
    return {'design_hit': any(_text(c.get('design')) in accepted for c in candidates),
            'primary_hit': any(c.get('design') == primary for c in candidates),
            'recommended_hit': _text(recommended.get('design')) in accepted,
            'recommended_primary': recommended.get('design') == primary,
            'lenient_hit': bool(lenient_matches) if case['case_id'] == 'idea-immigration-wages' else None,
            'lenient_matches': lenient_matches, 'gold_design': primary, 'design_hit_designs': sorted(accepted),
            'recommended_option_id': recommended_id, 'recommended_design': recommended.get('design'),
            'candidate_count': len(candidates), 'candidate_count_valid': 2 <= len(candidates) <= 3,
            'candidate_field':candidate_field,'field_aliases_used':aliases,
            'candidate_field_names_canonical':candidate_field=='candidates' and not aliases,
            'candidate_designs_valid': bool(candidates) and all(_text(c.get('design')) in {'DID','IV','SSIV'} for c in candidates),
            'candidate_details': details, 'citation_compliance': bool(details) and all(d['compliant'] for d in details),
            'citation_compliance_strict':bool(details) and all(d['compliant_strict'] for d in details),
            'confirmation_choices': choices,
            'confirmation_zero': {'selection_source': selection.get('source'), 'selected_option_id': selection.get('option_id'),
                'automatic_recommended_selection': bool(recommended_id and selection.get('source') == 'evaluation_recommended'
                    and selection.get('option_id') == recommended_id and selection.get('status') == 'selected'),
                'four_confirmations_recorded': len(choices) == 4},
            'ledger_card_ids': ledger_ids, 'ledger_unknown_card_ids': sorted(set(ledger_ids) - set(cards)),
            'ledger_card_citation_compliance': bool(ledger) and set(ledger_ids) <= set(cards),
            **audit}
