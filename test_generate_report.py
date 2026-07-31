import os

from seed import seed_database
from generate_report import (
    FinancialReporterSubAgent,
    generate_financial_report_markdown,
    run_autonomous_financial_report_agent,
)
from agent_bridge import load_agent_definition, run_agent_from_definition


def setup_module():
    seed_database()


def test_autonomous_agent_generates_report_with_branching_logic():
    result = run_autonomous_financial_report_agent()

    assert result["status"] == "completed"
    assert result["phase"] == "completed"
    assert result["report_path"].endswith("financial_report.md")
    assert os.path.exists(result["report_path"])
    assert result["decision"]["action"] in {"recommend_upgrade", "escalate", "monitor"}
    assert result["decision"]["severity"] in {"low", "medium", "high"}
    assert "phase_results" in result
    assert "financial_context" in result["phase_results"]


def test_legacy_import_name_still_works():
    assert callable(generate_financial_report_markdown)


def test_structured_sub_agent_has_role_and_tool_registry():
    agent = FinancialReporterSubAgent()

    assert agent.config.name == "financial_reporter"
    assert agent.config.description
    assert agent.config.system_prompt
    assert "collect_financial_context" in agent.tools
    assert "analyze_quota_risk" in agent.tools
    assert "analyze_subscription_leaks" in agent.tools
    assert "generate_markdown_report" in agent.tools


def test_agent_bridge_loads_definition_and_runs_report():
    definition = load_agent_definition()
    result = run_agent_from_definition(definition)

    assert definition["name"] == "financial_reporter"
    assert result["status"] == "completed"
    assert result["sub_agent"] == "financial_reporter"
