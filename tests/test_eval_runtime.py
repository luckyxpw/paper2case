import json
from types import SimpleNamespace

import pytest

from p2c.config import LLMConfig
from p2c.llm_cli import CLISpec,SkillCLIProvider,parse_output
from p2c.evaluation.runtime import materialize_artifacts,SkillResult,audit_calls
from p2c.evaluation.cases import ReviewQuerySpec
from test_evaluation import query


@pytest.mark.parametrize("runtime",["claude","codex"])
@pytest.mark.parametrize("execution_authorized",[False,True])
def test_query_runtime_enables_only_registered_mcp_and_keeps_auth_defaults(tmp_path,monkeypatch,runtime,execution_authorized):
    workspace=tmp_path/"outside";workspace.mkdir()
    command=[];inputs=[]
    records=[{"type":"assistant","message":{"model":"actual-reported", "content":[
        {"type":"tool_use","name":"mcp__paper2case__get_card","input":{"card_id":"T:demo:IV-WEAK"}}]}},
        {"type":"result","structured_output":{"ok":True},"usage":{"input_tokens":12,"output_tokens":5}}]
    stdout="\n".join(json.dumps(r) for r in records)
    class Process:
        returncode=0
        def __init__(self,argv,**kwargs):
            command.extend(argv)
            assert kwargs["cwd"]==workspace
            assert "OPENAI_API_KEY" not in kwargs["env"]
            assert "ANTHROPIC_API_KEY" not in kwargs["env"]
        def communicate(self,prompt,timeout):inputs.append(prompt);return stdout,""
    monkeypatch.setattr("p2c.llm_cli.subprocess.Popen",Process)
    spec=CLISpec(runtime+"_cli",("native",),"version","--json-schema --output-schema",default_model="account-default")
    provider=SkillCLIProvider(spec,workspace,{"command":"uv","args":["serve"]},tmp_path/"trace",execution_authorized=execution_authorized)
    result=provider.generate(settings=LLMConfig(),system="system",user="idea",schema={"type":"object"},schema_name="Result")
    assert result.error is None and json.loads(result.text)=={"ok":True}
    assert result.metadata["actual_model"]=="actual-reported"
    assert result.metadata["selected_default_model"]=="account-default"
    assert result.metadata["tool_calls"][0]["name"]=="mcp__paper2case__get_card"
    assert "--safe-mode" not in command and "--disable-slash-commands" not in command
    assert "account-default" in command and "installed" in inputs[0]
    assert __import__("pathlib").Path(result.metadata["trace_path"]).is_file()
    if runtime=="codex":
        assert "workspace-write" in command and "--ignore-user-config" in command
        assert ('mcp_servers.paper2case.tools.run_stata.approval_mode="approve"' in command)==execution_authorized
        assert "approval_policy=\"never\"" in command
        assert 'mcp_servers.paper2case.startup_timeout_sec=120' in command
        assert 'mcp_servers.paper2case.required=true' in command
        assert 'mcp_servers.paper2case.startup_readiness="connection"' in command
    else:assert "Read,Write,Edit,Skill" in command and "--strict-mcp-config" in command


def test_codex_startup_floor_preserves_longer_registration_without_mutating_it(tmp_path):
    original={'command':'native','args':['serve'],'startup_timeout_sec':300,'required':False}
    provider=SkillCLIProvider(CLISpec('codex_cli',('codex',),'version',''),tmp_path,original,tmp_path/'trace')
    assert original['startup_timeout_sec']==300 and original['required'] is False
    assert provider.mcp_entry['startup_timeout_sec']==300 and provider.mcp_entry['required'] is True
    assert provider.cache_metadata['mcp_connection_policy']['startup_readiness']=='connection'


def test_extraction_still_rejects_tool_use_by_default():
    spec=CLISpec("codex_cli",("native",),"version","")
    stdout=json.dumps({"type":"item.completed","item":{"type":"mcp_tool_call"}})+"\n"+json.dumps({"type":"item.completed","item":{"type":"agent_message","text":'{"ok":true}'}})
    assert parse_output(spec,stdout,"",0).error=="CLIToolUseError"
    assert parse_output(spec,stdout,"",0,allow_tools=True).error is None


def test_structured_transport_persists_fixed_artifacts_without_executing_model_code(tmp_path):
    result=SkillResult(query_spec=ReviewQuerySpec.model_validate(query()),conclusion="Draft",
        confirmation_choices=["one","two","three"],ledger_markdown="# Ledger\n未落盘\n`malicious code is data`\n")
    saved=materialize_artifacts(tmp_path,result,{})
    assert saved["artifact_writer"]=="runner_structured_output" and not saved["ledger_created_by_runtime"]
    assert (tmp_path/"paper2case_outputs/study/query_spec.json").is_file()
    assert (tmp_path/"paper2case_outputs/study/retrieval.json").is_file()
    assert "传输记录" in saved["ledger_markdown"]
    assert list(tmp_path.iterdir())==[tmp_path/"paper2case_outputs"]


def test_runtime_audit_checks_actual_calls_jel_and_filter_propagation():
    q=ReviewQuerySpec.model_validate(query(as_of_year=2004,exclude_paper_ids=["original"])).model_dump(mode="json")
    args={"as_of_year":2004,"exclude_paper_ids":["original"],"x_jel":["O13"],"y_jel":["D74"]}
    calls=[{"tool":"search_same_question","status":"in_progress","arguments":{}},
           {"tool":"search_same_question","status":"completed","arguments":args}]
    assert audit_calls(calls,q)=={"tool_names":["search_same_question"],"filter_violations":[],"jel_violations":[]}
    calls[-1]["arguments"]={}
    result=audit_calls(calls,q)
    assert result["filter_violations"] and result["jel_violations"]


def test_e2e_timeout_is_separate_from_extraction_timeout(tmp_path,monkeypatch):
    from p2c.config import AppConfig,project_root
    from p2c.evaluation import runtime as module
    from p2c.llm import LLMError
    config=AppConfig()
    config.eval.e2e_timeout_seconds=1200
    monkeypatch.setattr(module,"skill_path",lambda *a:project_root()/"agent/skills/paper2case/SKILL.md")
    monkeypatch.setattr(module,"registration",lambda *a:{"command":"uv","args":[]})
    monkeypatch.setattr(module,"probe_cli",lambda *a,**k:CLISpec("codex_cli",("native",),"version",""))
    monkeypatch.setattr(module.tempfile,"mkdtemp",lambda **k:str(tmp_path))
    def factory(settings,**kwargs):
        assert settings.llm.cli_timeout_seconds==1200
        assert config.llm.cli_timeout_seconds==300
        def complete(**kwargs):
            assert '"candidates"' in kwargs['user'] and '"precedent_card_ids"' in kwargs['user']
            raise LLMError("bounded timeout")
        return SimpleNamespace(complete=complete,last_request_hash="test")
    result=module.run_skill(config,runtime="codex",idea_text="synthetic",client_factory=factory)
    assert result["status"]=="failed" and result["e2e_timeout_seconds"]==1200
