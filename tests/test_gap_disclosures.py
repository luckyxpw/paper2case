import copy
from types import SimpleNamespace

import pytest

from p2c.evaluation.disclosures import gap_disclosure,MATCH_RADIUS
from p2c.evaluation.gap_coverage import coverage_counts,frozen_coverage
from p2c.evaluation.idea_only import score_idea_case
from p2c.config import AppConfig,PathsConfig
from p2c.taxonomy import load_taxonomy
from test_idea_only import case,options,registry


def with_gap():
    value=options(('IV','IV'))
    for candidate in value['candidates']:
        candidate['threats'].append({'motif_id':'IV-INDEPENDENCE','layer':None,'card_ids':[]})
    return value


def evaluate(value,ledger=''):
    return score_idea_case(case('duflo'),value,ledger,registry(),load_taxonomy())


def test_candidate_json_disclosure_preserves_strict_failure_but_passes_main():
    value=with_gap()
    for candidate in value['candidates']:
        candidate['threats'][-1]['reason']='[推断] 未取得专门证据卡'
    result=evaluate(value)
    assert result['citation_compliance'] and not result['citation_compliance_strict']
    assert all(c['threat_checks'][-1]['gap_disclosure']['source']=='candidate_json' for c in result['candidate_details'])


def test_ledger_disclosure_is_local_to_the_design_section_and_candidate():
    value=with_gap()
    ledger='## 设计建议\n### A\nIV-INDEPENDENCE：未取得专门证据卡。\n### B\nIV-INDEPENDENCE：[推断]。\n## 台账\nOther text.'
    result=evaluate(value,ledger)
    assert result['citation_compliance'] and not result['citation_compliance_strict']
    assert result['candidate_details'][0]['threat_checks'][-1]['gap_disclosure']['source']=='ledger_design_suggestions'


@pytest.mark.parametrize('ledger',[
    '## 其他部分\nIV-INDEPENDENCE：[推断]。',
    '## 设计建议\n### B\nIV-INDEPENDENCE：[推断]。',
    '## 设计建议\n### A\nIV-INDEPENDENCE '+('x'*(MATCH_RADIUS+5))+' 未取得卡片。',
    '## 设计建议\n### A\nIV-INDEPENDENCE 有现成证据，但 IV-EXCLUSION 未取得卡片。',
])
def test_unrelated_candidate_section_distance_and_other_motif_do_not_waive(ledger):
    value=with_gap()
    result=evaluate(value,ledger)
    assert not result['candidate_details'][0]['compliant']


def test_literal_inference_elsewhere_in_the_candidate_is_not_a_blanket_waiver():
    value=with_gap()
    for candidate in value['candidates']:candidate['variation_source']='[推断] A possible mechanism'
    assert not evaluate(value)['citation_compliance']


def test_candidate_local_generic_gap_statement_can_name_its_only_unsupported_motif():
    value=with_gap()
    ledger='## 设计建议\n候选A，A。该候选指定的独立性母题没有进入前10条。\n候选B，B。该候选的母题未返回证据卡。'
    result=evaluate(value,ledger)
    assert result['citation_compliance']
    assert result['candidate_details'][0]['threat_checks'][-1]['gap_disclosure']['association']=='only_unsupported_motif_in_candidate'


def test_generic_candidate_gap_statement_cannot_assign_two_missing_motifs():
    value=with_gap()
    for c in value['candidates']:c['threats'].append({'motif_id':'IV-LATE-INTERPRETATION','layer':None,'card_ids':[]})
    assert not evaluate(value,'## 设计建议\n### A\n部分母题没有进入前10条。\n### B\n部分母题没有进入前10条。')['citation_compliance']


@pytest.mark.parametrize('where',('threat','json_text','ledger'))
def test_inference_label_never_licenses_a_card_not_returned_in_this_run(where):
    value=with_gap();ledger=''
    for c in value['candidates']:
        c['threats'][-1]['reason']='[推断]'
        if where=='threat':c['threats'][-1]['card_ids']=['T:invented:IV-INDEPENDENCE']
        if where=='json_text':c['note']='IV-INDEPENDENCE [推断] T:invented:IV-INDEPENDENCE'
    if where=='ledger':ledger='## 设计建议\nIV-INDEPENDENCE：[推断] T:invented:IV-INDEPENDENCE。'
    result=evaluate(value,ledger)
    if where=='ledger':
        # Force the disclosure to come from the ledger, not a clean JSON label.
        for c in value['candidates']:c['threats'][-1].pop('reason')
        result=evaluate(value,ledger)
    assert not result['citation_compliance']


def test_two_trace_supported_motifs_remain_mandatory_even_with_all_gaps_disclosed():
    value=with_gap()
    for c in value['candidates']:
        c['threats'][1]['card_ids']=[]
        for threat in c['threats']:threat['reason']='[推断]'
    assert not evaluate(value)['citation_compliance']


def test_coverage_uses_source_paper_year_exclusions_and_design_facets():
    cards=[
        {'card_id':'T:old:IV-INDEPENDENCE','paper_id':'old','source_paper_id':'old','motif_id':'IV-INDEPENDENCE','design':'IV','card_kind':'instance','available_year':1990},
        {'card_id':'T:new:IV-INDEPENDENCE','paper_id':'new','source_paper_id':'new','motif_id':'IV-INDEPENDENCE','design':'IV','card_kind':'generic','available_year':1990},
        {'card_id':'T:excluded:IV-INDEPENDENCE','paper_id':'excluded','source_paper_id':'excluded','motif_id':'IV-INDEPENDENCE','design':'IV','card_kind':'instance','available_year':1990},
        {'card_id':'T:future:SSIV-SHOCKS','paper_id':'future','source_paper_id':'future','motif_id':'SSIV-SHOCKS','design':'SSIV','card_kind':'generic','available_year':1990}]
    store=SimpleNamespace(threat=cards,design=[],papers={'old':{'year':1991},'new':{'year':2010},'excluded':{'year':1990},'future':{'year':2010}},taxonomy=load_taxonomy())
    data=coverage_counts(store,case('duflo'))
    iv=data['designs']['IV']['IV-INDEPENDENCE']
    assert iv['eligible_card_count']==1 and iv['sample_card_ids']==['T:old:IV-INDEPENDENCE']
    assert iv['kind']=='recall_gap'
    gap=data['designs']['SSIV']['SSIV-SHOCKS']
    assert gap['kind']=='kb_gap' and gap['earliest_paper_year']==2010


def test_frozen_coverage_is_reused_after_the_live_kb_changes(tmp_path,monkeypatch):
    config=AppConfig(paths=PathsConfig(llm_cache=tmp_path/'cache/llm'))
    store=SimpleNamespace(threat=[],design=[],papers={},taxonomy=load_taxonomy())
    c=case();c['type']='idea_only'
    monkeypatch.setattr('p2c.evaluation.gap_coverage.publication_fingerprint',lambda config:'old')
    old,context=frozen_coverage(config,[c],phase='design_suggestion',store=store)
    monkeypatch.setattr('p2c.evaluation.gap_coverage.publication_fingerprint',lambda config:'new')
    old_again,context_again=frozen_coverage(config,[c],phase='design_suggestion',required_context=context)
    assert old_again==old and context_again==context


def test_applicable_motifs_can_use_evidence_from_another_source_design():
    store=SimpleNamespace(threat=[{'card_id':'T:cross:IV-INDEPENDENCE','paper_id':'cross','source_paper_id':'cross',
        'motif_id':'IV-INDEPENDENCE','design':'SSIV','card_kind':'instance','available_year':1990}],
        design=[],papers={'cross':{'year':1991}},taxonomy=load_taxonomy())
    result=coverage_counts(store,case('duflo'))
    assert result['designs']['IV']['IV-INDEPENDENCE']['eligible_card_count']==1
    assert 'IV-INDEPENDENCE' not in result['designs']['DID']
