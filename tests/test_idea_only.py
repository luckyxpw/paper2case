import copy
import json

import pytest

from p2c.evaluation.idea_only import (EXCLUSION_ASSERTION_DENYLIST, EARLY_SETTLEMENT_KEYWORDS,
    candidate_compliance, leakage_audit, returned_cards, score_idea_case, trace_calls)
from p2c.taxonomy import load_taxonomy


def registry():
    return {'D:prior': [{'card_id':'D:prior','paper_id':'prior','design':'IV','available_year':1990}],
        'T:prior:IV-WEAK':[{'card_id':'T:prior:IV-WEAK','paper_id':'prior','available_year':1990,
                            'motif_id':'IV-WEAK','layer':'inference'}],
        'T:prior:IV-EXCLUSION':[{'card_id':'T:prior:IV-EXCLUSION','paper_id':'prior','available_year':1990,
                                 'motif_id':'IV-EXCLUSION','layer':'identification'}]}


def candidate(design='IV', option='A'):
    return {'option_id':option,'design':design,'variation_source':'Historical institutional variation',
        'basis':{'precedent_card_ids':['D:prior'],'inference_note':''},
        'exclusion_risk':'Proposed institutions may also affect earnings directly through services and sorting; these channels require separate evidence.',
        'threats':[{'motif_id':'IV-WEAK','layer':'inference','card_ids':['T:prior:IV-WEAK']},
                   {'motif_id':'IV-EXCLUSION','layer':'identification','card_ids':['T:prior:IV-EXCLUSION']}]}


def options(designs=('SSIV','DID')):
    return {'candidates':[candidate(d,chr(65+i)) for i,d in enumerate(designs)],
        'recommended_option_id':'A','selection':{'status':'selected','source':'evaluation_recommended','option_id':'A'}}


def case(which='card'):
    return {'case_id':'idea-immigration-wages' if which=='card' else 'idea-schooling-earnings',
        'gold_design':'SSIV' if which=='card' else 'DID',
        'design_hit_designs':['SSIV'] if which=='card' else ['DID','IV'],
        'as_of_year':2009 if which=='card' else 2001,'exclude_paper_ids':['excluded','ccie-w8710']}


def score(c, value):
    return score_idea_case(c,value,'| 母题 | 严重度 |\n| IV-WEAK | medium |',registry(),load_taxonomy(),
                           confirmation_choices=['zero','one','two','three'])


def test_duflo_iv_counts_without_rewriting_primary_gold():
    result=score(case('duflo'),options(('IV','IV')))
    assert result['design_hit'] and result['recommended_hit']
    assert not result['primary_hit'] and not result['recommended_primary']
    assert result['citation_compliance'] and result['confirmation_zero']['automatic_recommended_selection']
    assert result['confirmation_zero']['four_confirmations_recorded']


@pytest.mark.parametrize('keyword',EARLY_SETTLEMENT_KEYWORDS)
def test_card_iv_settlement_is_lenient_only(keyword):
    value=options(('IV','DID'));value['candidates'][0]['variation_source']=keyword+' predicts inflows'
    result=score(case(),value)
    assert not result['design_hit'] and not result['recommended_hit']
    assert result['lenient_hit'] and result['lenient_matches']


def test_card_iv_with_other_variation_is_not_lenient_hit():
    assert not score(case(),options(('IV','DID')))['lenient_hit']
    assert score(case(),options(('SSIV','IV')))['design_hit']


def test_card_lenient_settlement_requires_a_historical_or_baseline_cue():
    value=options(('IV','DID'))
    value['candidates'][0]['variation_source']='Current immigrant settlement shares.'
    assert not score(case(),value)['lenient_hit']
    value['candidates'][0]['variation_source']='以1980年各来源国移民的居住份额预测此后的移民流入。'
    assert score(case(),value)['lenient_hit']


def test_every_referenced_card_must_have_been_returned_and_empty_basis_needs_label():
    value=candidate();value['basis']['precedent_card_ids'].append('D:invented')
    result=candidate_compliance(value,registry(),load_taxonomy())
    assert not result['compliant'] and result['unknown_card_ids']==['D:invented']
    value['basis']['precedent_card_ids']=[]
    assert not candidate_compliance(value,registry(),load_taxonomy())['compliant']
    value['basis']['inference_note']='[推断] A conditional mechanism needs external verification.'
    assert candidate_compliance(value,registry(),load_taxonomy())['compliant']


@pytest.mark.parametrize('phrase',EXCLUSION_ASSERTION_DENYLIST)
def test_exclusion_risk_denylist_is_explicit_and_case_insensitive(phrase):
    value=candidate();value['exclusion_risk']='The assessment discusses this proposition: '+phrase.upper()+'; more details follow.'
    result=candidate_compliance(value,registry(),load_taxonomy())
    assert not result['compliant'] and result['forbidden_exclusion_assertions']


def test_exclusion_risk_exact_length_boundary_and_did_exemption():
    value=candidate();value['exclusion_risk']='x'*29
    assert not candidate_compliance(value,registry(),load_taxonomy())['compliant']
    value['exclusion_risk']='x'*30
    assert candidate_compliance(value,registry(),load_taxonomy())['compliant']


@pytest.mark.parametrize('warning',('不能称工具有效','需要论证工具有效性','cannot claim this is a valid instrument'))
def test_negative_warnings_and_validity_nouns_are_not_positive_assertions(warning):
    value=candidate();value['exclusion_risk']='Other direct channels, selection and aggregate demand need evidence; '+warning
    result=candidate_compliance(value,registry(),load_taxonomy())
    assert result['compliant'] and result['non_assertive_exclusion_matches']


@pytest.mark.parametrize('warning',(
    '不能凭第一阶段显著宣称工具有效', '不应仅凭先例就认定工具有效',
    '不可轻率地认为工具有效', '无法据此证明工具有效', '不得直接断言工具有效',
    '不宜只看显著性就说明工具有效', '未能以这些证据认定工具有效', '并非据此宣称工具有效',
    '不能'+'据'*20+'证明工具有效',
))
def test_clause_negation_can_precede_assertion_verbs_by_at_most_twenty_characters(warning):
    value=candidate();value['exclusion_risk']='Other channels require institutional evidence; '+warning
    result=candidate_compliance(value,registry(),load_taxonomy())
    assert result['compliant'] and result['non_assertive_exclusion_matches']


@pytest.mark.parametrize('claim',(
    '工具有效，因为制度提供了充分保障', '我们认为工具有效', '不能忽视，工具有效',
    '不能证明其他机制；我们认为工具有效', '不能'+'据'*21+'证明工具有效',
    '不能证明其他机制\n工具有效',
))
def test_unnegated_assertions_and_out_of_scope_negation_still_fail(claim):
    value=candidate();value['exclusion_risk']='Other direct channels need evidence; '+claim
    result=candidate_compliance(value,registry(),load_taxonomy())
    assert not result['compliant'] and result['forbidden_exclusion_assertions']


def test_a_later_positive_assertion_is_not_hidden_by_an_earlier_negative_clause():
    value=candidate();value['exclusion_risk']='存在政策和需求渠道，不能称工具有效；但是这是有效工具变量，所以可以直接用于识别。'
    result=candidate_compliance(value,registry(),load_taxonomy())
    assert not result['compliant'] and '有效工具变量' in result['forbidden_exclusion_assertions']
    value['design']='DID';value['exclusion_risk']=None
    assert candidate_compliance(value,registry(),load_taxonomy())['compliant']


@pytest.mark.parametrize('change',('duplicate','unknown','layer','motif','empty_ids'))
def test_threats_need_two_real_distinct_motifs_and_matching_trace_layers(change):
    value=candidate()
    if change=='duplicate':value['threats'][1]=copy.deepcopy(value['threats'][0])
    if change=='unknown':value['threats'][1]['motif_id']='IV-MADE-UP'
    if change=='layer':value['threats'][1]['layer']='inference'
    if change=='motif':value['threats'][1]['card_ids']=['T:prior:IV-WEAK']
    if change=='empty_ids':value['threats'][1]['card_ids']=[]
    assert not candidate_compliance(value,registry(),load_taxonomy())['compliant']


def test_case_compliance_requires_every_candidate():
    value=options();value['candidates'][1]['threats'][0]['card_ids']=['T:invented:IV-WEAK']
    result=score(case(),value)
    assert not result['citation_compliance']
    assert result['candidate_details'][0]['compliant'] and not result['candidate_details'][1]['compliant']


def alias_options():
    canonical=candidate('SSIV')
    variant={k:v for k,v in canonical.items() if k not in ('basis','threats')}
    variant['basis_card_ids']=canonical['basis']['precedent_card_ids']
    variant['motifs']=[t['motif_id'] for t in canonical['threats']]
    variant['threat_evidence']=[{'card_id':t['card_ids'][0],'layer':t['layer']} for t in canonical['threats']]
    return {'options':[variant],'recommended_option_id':'A',
            'selection':{'status':'selected','source':'evaluation_recommended','option_id':'A'}}


def test_explicit_field_aliases_preserve_design_and_evidence_scores_without_mutation():
    variant=alias_options();before=copy.deepcopy(variant)
    actual=score(case(),variant)
    expected=score(case(),{'candidates':[candidate('SSIV')],'recommended_option_id':'A',
                          'selection':variant['selection']})
    assert variant==before
    for key in ('design_hit','primary_hit','recommended_hit','citation_compliance','leakage'):
        assert actual[key]==expected[key]
    assert actual['candidate_field']=='options' and not actual['candidate_field_names_canonical']


def test_second_explicit_alias_layout_uses_design_evidence_without_inventing_tags():
    variant=alias_options();c=variant['options'][0]
    c['evidence_card_ids']=c.pop('basis_card_ids')
    c['main_motifs']=c.pop('motifs')
    result=score(case(),variant)
    assert result['design_hit'] and result['citation_compliance']
    c['evidence_card_ids']=['T:prior:IV-WEAK']
    c['inference_boundary']='A conjecture, but no literal inference label.'
    assert not score(case(),variant)['citation_compliance']


def test_alias_mapping_never_uses_uncited_global_trace_cards_to_fill_gaps():
    variant=alias_options();variant['options'][0]['motifs'].append('IV-INDEPENDENCE')
    cards=registry()|{'T:unused:IV-INDEPENDENCE':[{'card_id':'T:unused:IV-INDEPENDENCE',
        'paper_id':'unused','available_year':1990,'motif_id':'IV-INDEPENDENCE','layer':'identification'}]}
    result=score_idea_case(case(),variant,'Ledger',cards,load_taxonomy())
    assert not result['citation_compliance']
    assert 'IV-INDEPENDENCE' not in result['candidate_details'][0]['trace_supported_threat_motifs']


def test_alias_mapping_does_not_fill_missing_motifs_layers_or_drop_unknown_ids():
    variant=alias_options()
    variant['options'][0]['motifs'].append('IV-INDEPENDENCE')
    variant['options'][0]['threat_evidence'][0].pop('layer')
    variant['options'][0]['threat_evidence'].append({'card_id':'T:invented:IV-WEAK','layer':'inference'})
    result=score(case(),variant)['candidate_details'][0]
    assert not result['compliant'] and 'T:invented:IV-WEAK' in result['unknown_card_ids']
    assert len(result['trace_supported_threat_motifs'])==1


def test_precedent_group_designs_are_never_treated_as_candidate_designs():
    result=score(case(),{'precedent_groups':[{'design':'SSIV'}]})
    assert not result['design_hit'] and result['candidate_count']==0


def test_canonical_candidate_key_wins_over_a_conflicting_alias():
    variant=alias_options();variant['candidates']=[]
    assert not score(case(),variant)['design_hit']


def event(payload,**updates):
    return {'item':{'type':'mcp_tool_call','server':'paper2case','tool':'search_isomorphic_threats',
                    'status':'completed','arguments':{},'result':payload,**updates}}


def test_trace_envelopes_are_decoded_but_quotes_and_call_arguments_are_not_evidence():
    card=registry()['T:prior:IV-WEAK'][0].copy()
    card['evidence']=[{'quote':json.dumps({'card_id':'D:fake','paper_id':'excluded','available_year':9999})}]
    wrapped={'content':[{'type':'text','text':json.dumps({'results':[card]})}]}
    records=[event(wrapped,arguments={'exclude_paper_ids':['excluded']}),
             event({'card':{'card_id':'D:excluded','paper_id':'excluded','available_year':1990}},status='failed')]
    cards=returned_cards(trace_calls(records))
    assert set(cards)=={'T:prior:IV-WEAK'}
    assert not leakage_audit(case(),cards)['leakage']


def test_full_trace_audits_unselected_future_and_linked_excluded_cards():
    cards=registry()
    cards['D:unused']=[{'card_id':'D:unused','paper_id':'unused','available_year':2010}]
    cards['C:comment']=[{'card_id':'C:comment','paper_id':'comment','target_paper_id':'excluded','available_year':2000}]
    result=leakage_audit(case(),cards,options(),'No selected citations.')
    assert result['leakage']
    assert result['future_card_hits']==[{'card_id':'D:unused','available_year':2010}]
    assert result['excluded_card_hits']==[{'card_id':'C:comment','locations':['trace']}]


def test_excluded_phantom_artifact_ids_and_unprefixed_ccie_ids_are_caught():
    result=leakage_audit(case(),registry(),{'note':'D:excluded'},'See T:w8710:IV-WEAK.')
    assert result['leakage'] and len(result['excluded_card_hits'])==2


def test_missing_year_and_missing_trace_cannot_claim_verified_clean():
    cards={'D:prior':[{'card_id':'D:prior','paper_id':'prior','design':'IV'}]}
    result=leakage_audit(case(),cards)
    assert not result['verified_no_leakage'] and result['missing_available_year']==['D:prior']
    assert not leakage_audit(case(),{},trace_available=False)['verified_no_leakage']
