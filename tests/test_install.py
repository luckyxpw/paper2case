import json
import re
import subprocess

import pytest

from p2c.config import AppConfig
from p2c import install as module


def test_doctor_reports_bundled_ccie_and_missing_or_unreadable_files(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    from p2c.config import PathsConfig
    config=AppConfig(paths=PathsConfig(kb=tmp_path/'kb',database=tmp_path/'kb/database.duckdb',index=tmp_path/'kb/index'))
    path=config.paths.kb/'cards_design_ccie.parquet'
    missing=module.knowledge_base_status(config)['ccie_light']
    assert not missing['exists'] and missing['cards']==0 and 'p2c ccie' in missing['warning']
    path.parent.mkdir()
    pq.write_table(pa.Table.from_pylist([{'card_id':'D:test'}]),path)
    assert module.knowledge_base_status(config)['ccie_light']=={'exists':True,'cards':1,'warning':None}
    path.write_bytes(b'invalid parquet fixture')
    assert 'unreadable' in module.knowledge_base_status(config)['ccie_light']['warning']


@pytest.fixture
def installer(tmp_path,monkeypatch):
    paths={"claude":tmp_path/"claude.json","codex":tmp_path/"config.toml"}
    paths["claude"].write_text(json.dumps({"theme":"keep","mcpServers":{"other":{"command":"other"}}}),encoding="utf-8")
    paths["codex"].write_text('model="keep"\n[mcp_servers.other]\ncommand="other"\n',encoding="utf-8")
    desired={"command":"uv","args":["run","--project","repo","python","-m","p2c","serve"]}
    monkeypatch.setattr(module,"config_path",lambda target,scope,project=None:paths[target])
    monkeypatch.setattr(module,"launcher",lambda:desired)
    monkeypatch.setattr(module,"probe",lambda target,config:((target,),target+" version"))
    monkeypatch.setattr(module,"skill_path",lambda target,scope,project=None:tmp_path/target/"skills/paper2case/SKILL.md")
    calls=[];switch={"fail":False}
    def execute(argv,**kwargs):
        calls.append((argv,kwargs))
        target=argv[0];path=paths[target]
        remove=argv[2]=="remove"
        if switch["fail"] and not remove:
            path.write_text("broken",encoding="utf-8")
            return subprocess.CompletedProcess(argv,1,"","")
        if target=="claude":
            value=json.loads(path.read_text(encoding="utf-8"))
            if remove:value["mcpServers"].pop("paper2case",None)
            else:value["mcpServers"]["paper2case"]=desired|{"type":"stdio"}
            path.write_text(json.dumps(value),encoding="utf-8")
        else:
            text=path.read_text(encoding="utf-8")
            text=re.sub(r"\n\[mcp_servers.paper2case\][^\[]*","",text)
            if not remove:text+='\n[mcp_servers.paper2case]\ncommand="uv"\nargs='+json.dumps(desired["args"])+'\n'
            path.write_text(text,encoding="utf-8")
        return subprocess.CompletedProcess(argv,0,"OK","")
    monkeypatch.setattr(module,"execute",execute)
    return AppConfig(),paths,calls,switch,tmp_path


def test_dry_run_writes_nothing_and_user_install_preserves_unrelated_configs(installer):
    config,paths,calls,_,_=installer
    before={k:p.read_bytes() for k,p in paths.items()}
    preview=module.install(config,dry_run=True)
    assert all(r["status"]=="would_add" and r["backup_required"] for r in preview["registrations"])
    assert not calls and before=={k:p.read_bytes() for k,p in paths.items()}
    assert not module.skill_path("codex","user").exists()
    result=module.install(config)
    assert len(calls)==2 and all(r["status"]=="installed" for r in result["registrations"])
    for row in result["registrations"]:
        assert __import__("pathlib").Path(row["backup"]).read_bytes()==before[row["target"]]
        assert "other" in paths[row["target"]].read_text(encoding="utf-8")
    assert all(r["status"]=="unchanged" for r in module.install(config)["registrations"])
    assert len(calls)==2


def test_skill_update_has_backup_and_keeps_adjacent_files(installer):
    config,_,_,_,_=installer
    path=module.skill_path("claude","user")
    path.parent.mkdir(parents=True)
    path.write_text("older skill",encoding="utf-8")
    adjacent=path.parent/"personal.txt"
    adjacent.write_text("keep",encoding="utf-8")
    row=module.install(config,target="claude")["registrations"][0]["skill"]
    assert __import__("pathlib").Path(row["backup"]).read_text(encoding="utf-8")=="older skill"
    assert path.read_bytes()==(module.project_root()/"agent/skills/paper2case/SKILL.md").read_bytes()
    assert adjacent.read_text(encoding="utf-8")=="keep"
    reference=path.parent/"references/analysis-plan.md"
    assert reference.read_bytes()==(module.project_root()/"agent/skills/paper2case/references/analysis-plan.md").read_bytes()
    reference.write_text("stale",encoding="utf-8")
    assert module.install(config,target="claude")["registrations"][0]["skill"]["status"]=="installed"
    assert reference.read_text(encoding="utf-8")!="stale"


def test_failed_native_registration_restores_backup(installer):
    config,paths,_,switch,_=installer
    before=paths["claude"].read_bytes()
    switch["fail"]=True
    with pytest.raises(RuntimeError):module.install(config,target="claude")
    assert paths["claude"].read_bytes()==before


def test_project_codex_registration_uses_project_home_and_structured_argv(installer):
    config,paths,calls,_,tmp=installer
    result=module.install(config,target="codex",scope="project",project=tmp)
    assert result["registrations"][0]["status"]=="installed"
    assert calls[0][1]["env"]["CODEX_HOME"]==str(paths["codex"].parent)
    assert calls[0][1]["cwd"]==tmp
    assert "--" in calls[0][0]


def test_both_target_installs_available_cli_when_other_is_missing(installer,monkeypatch):
    config,paths,_,_,_=installer
    def probe(target,config):
        if target=="claude":raise module.CLIUnavailableError("not installed")
        return (("codex",),"version")
    monkeypatch.setattr(module,"probe",probe)
    result=module.install(config,target="both")
    assert result["ok"]
    assert [r["status"] for r in result["registrations"]]==["unavailable","installed"]
    assert module.registration(paths["codex"],"codex")


@pytest.mark.parametrize("provider",["auto","deepseek"])
@pytest.mark.parametrize("key_present",[False,True])
def test_deepseek_doctor_is_private_offline_and_does_not_affect_health(installer,monkeypatch,provider,key_present):
    config,_,_,_,_=installer
    module.install(config)
    config.llm.provider=provider
    if key_present:monkeypatch.setenv("DEEPSEEK_API_KEY","sk-test-SENTINEL")
    else:monkeypatch.delenv("DEEPSEEK_API_KEY",raising=False)
    monkeypatch.setattr(module,"knowledge_base_status",lambda config:{"exists":True,"indexes_present":True})
    monkeypatch.setattr(module,"codex_binary_diagnostics",lambda **kwargs:{})
    monkeypatch.setattr("p2c.stata.runner.doctor",lambda *args,**kwargs:{})
    monkeypatch.setattr("openai.OpenAI",lambda **kwargs:pytest.fail("doctor must not construct an API client"))
    result=module.doctor(config)
    assert result["ok"] is True
    assert result["deepseek"]=={"key_present":key_present,"selected":provider=="deepseek"}
    assert "sk-test-SENTINEL" not in json.dumps(result)
