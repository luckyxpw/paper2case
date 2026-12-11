"""Keep committed text artifacts independent of this developer machine."""

from pathlib import Path
import re
import subprocess
import json

import pyarrow as pa
import pyarrow.parquet as pq


def machine_path_lines(text, project_root):
    # Normalize plain Windows paths, escaped JSON paths and forward slashes.
    value=re.sub(r'\\+', '/', text).casefold()
    root=re.sub(r'\\+', '/', str(project_root)).casefold()
    return [number for number,line in enumerate(value.splitlines(),1)
            if re.search(r'[a-z]:/(?:users|desktop)/',line) or root in line]


def test_tracked_text_has_no_machine_paths():
    root=Path(__file__).resolve().parents[1]
    tracked=subprocess.check_output(['git','ls-files','-z','--','*.md','*.json','*.csv','*.py'],cwd=root).decode('utf-8').split('\0')
    excluded={'docs/STATUS.md','docs/CODEX_PROMPTS.md'}
    failures=[]
    for name in tracked:
        if not name or name.startswith('reviews/') or name in excluded:continue
        path=root/name
        failures.extend(f'{name}:{line}' for line in machine_path_lines(path.read_text(encoding='utf-8'),root))
    assert not failures,'Machine-specific paths in tracked text:\n'+'\n'.join(failures)


def test_path_guard_detects_plain_escaped_and_slash_paths():
    root=Path('Z:/workspace/research')
    for separator in ('\\','\\\\','/'):
        for folder in ('Users','Desktop'):
            assert machine_path_lines('C:'+separator+folder+separator+'research',root)==[1]
    assert machine_path_lines('z:/workspace/research/output.json',root)==[1]
    assert not machine_path_lines('data/raw/pdfs/paper.pdf and /opt/tool/bin/program',root)


def parquet_release_issues(path, project_root):
    """Check nested strings too, including serialized extraction_meta JSON."""
    def strings(value):
        if isinstance(value,str):yield value
        elif isinstance(value,dict):
            for child in value.values():yield from strings(child)
        elif isinstance(value,(list,tuple)):
            for child in value:yield from strings(child)
    issues=[]
    for index,row in enumerate(pq.read_table(path).to_pylist()):
        for column,value in row.items():
            for text in strings(value):
                normalized=re.sub(r'\\+', '/',text).casefold()
                if (machine_path_lines(text,project_root) or
                        re.search(r'(?<![a-z0-9])[a-z]:/',normalized) or
                        normalized.startswith('/') or 'data/raw/' in normalized):
                    issues.append({'row':index,'column':column})
    return issues


def test_shipped_ccie_parquets_are_portable_and_contain_no_evidence():
    root=Path(__file__).resolve().parents[1]
    for name,count in [('cards_design_ccie.parquet',9717),('base_rates_method.parquet',465)]:
        path=root/'kb'/name
        assert pq.ParquetFile(path).metadata.num_rows==count
        assert not parquet_release_issues(path,root),name
    assert all(row['evidence']==[] for row in pq.read_table(root/'kb/cards_design_ccie.parquet',columns=['evidence']).to_pylist())


def test_parquet_guard_checks_nested_and_serialized_metadata(tmp_path):
    path=tmp_path/'fixture.parquet'
    local='C:'+'\\'+'Users'+'\\'+'example'
    pq.write_table(pa.Table.from_pylist([{'title':'clean','extraction_meta':{'note':json.dumps({'path':local})}},
        {'title':'data/raw/ccie/source.parquet','extraction_meta':{'note':'clean'}}]),path)
    assert parquet_release_issues(path,tmp_path)==[{'row':0,'column':'extraction_meta'},{'row':1,'column':'title'}]
