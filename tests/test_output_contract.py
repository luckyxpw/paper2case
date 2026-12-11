from pathlib import Path

from p2c.config import project_root
from p2c.evaluation.runner import ledger_motifs
from p2c.stata import execution as ex
from test_execution import study,accept_job
from test_gap_disclosures import with_gap,evaluate


def sample():
    return (Path(__file__).parent/'fixtures/summary_ledger.md').read_text(encoding='utf-8')


def test_summary_and_per_entry_disclosures_do_not_change_ledger_parsing():
    text=sample()
    assert ledger_motifs(text)=={'DID-PT-TREND'}
    assert ex.ledger_motifs(text)=={'DID-PT-TREND','DID-CONCURRENT'}
    scored=evaluate(with_gap(),text)
    assert scored['citation_compliance'] and not scored['citation_compliance_strict']
    assert all(c['threat_checks'][-1]['gap_disclosure']['source']=='ledger_design_suggestions' for c in scored['candidate_details'])


def test_backfill_preserves_summary_prose_header_and_every_non_status_cell(study):
    before=sample();(study/'ledger.md').write_text(before,encoding='utf-8')
    ex.render_do_files(study/'plan.json')
    accept_job(study,'did_cs',{'att':-.04,'pretrend_joint_p':.6})
    accept_job(study,'did_honest',{'breakdown_mbar':.25})
    ex.check_results(study)
    after=(study/'ledger.md').read_text(encoding='utf-8')
    assert (study/'work/ledger_before_execution.md').read_text(encoding='utf-8')==before
    changed=[]
    for old,new in zip(before.splitlines(),after.splitlines(),strict=True):
        if old==new:continue
        assert old.startswith('| DID-')
        assert old.split('|')[:-2]==new.split('|')[:-2]
        changed.append(new)
    assert len(changed)==2 and '未通过' in changed[0] and '待定' in changed[1]


def test_skill_and_fixture_share_the_exact_table_and_directory_contract():
    text=(project_root()/'agent/skills/paper2case/SKILL.md').read_text(encoding='utf-8')
    header=next(line for line in sample().splitlines() if line.startswith('| 母题 |'))
    assert header in text
    assert '## 结论摘要' in text and 'scratch/' in text and '不要放进 `work/`' in text
    assert '删除整个 `scratch/` 不影响结果' in text
