import pytest

from p2c.evaluation.cases import ReviewQuerySpec
from p2c.retrieval.a_same_question import search_same_question
from p2c.retrieval.b_isomorphic import search_isomorphic_threats
from test_evaluation import query
from test_retrieval import store,design,threat,Scores


@pytest.mark.parametrize('text',['环境监管','環境規制','환경 규제'])
def test_cjk_and_zero_bm25_warnings_preserve_jel_design_and_motif_ranking(text):
    cards=[design('z'),design('a')]
    s=store(design=cards,threat=[threat('z',1),threat('a',1)])
    a=search_same_question(s,text,'employment',design='DID')
    assert [r['card_id'] for r in a['results']]==['D:a','D:z']
    assert [r['score'] for r in a['results']]==[.1,.1]
    assert len(a['warnings'])==2 and 'CJK' in a['warnings'][0] and '0' in a['warnings'][1]
    b=search_isomorphic_threats(s,'DID',motif_ids=['DID-PT-TREND'],threat_text=text)
    assert [r['card_id'] for r in b['results']]==['T:a:DID-PT-TREND:1','T:z:DID-PT-TREND:1']
    assert [r['score'] for r in b['results']]==[1,1] and len(b['warnings'])==2


def test_english_nonzero_queries_have_no_warning_and_expansion_cjk_is_checked():
    cards=[design('a'),design('b')];threats=[threat('a',1),threat('b',1)]
    s=store(design=cards,threat=threats,indexes={'a':(Scores([10,5]),[c['card_id'] for c in cards]),
        'b':(Scores([10,5]),[c['card_id'] for c in threats])})
    a=search_same_question(s,'policy','employment')
    b=search_isomorphic_threats(s,'DID',threat_text='parallel trends')
    assert 'warnings' not in a and 'warnings' not in b
    assert [r['score_components']['bm25'] for r in a['results']]==[1,.5]
    assert [r['score_components']['bm25'] for r in b['results']]==[1,.5]
    assert 'CJK' in search_same_question(s,'policy','employment',expansion_terms=['环境'])['warnings'][0]


def test_queryspec_english_fields_are_optional_for_legacy_cases():
    old=ReviewQuerySpec.model_validate(query())
    assert old.x_query_en is None and old.y_query_en is None
    translated=ReviewQuerySpec.model_validate(query(x_query_en='rainfall income shock',y_query_en='civil conflict'))
    assert translated.x_query_en=='rainfall income shock' and translated.x_concept=='income'
