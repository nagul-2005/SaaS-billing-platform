import os
import re
from pathlib import Path

from generate_report import FinancialReporterSubAgent


AGENT_FILE = Path(__file__).resolve().parent / ".claude" / "agents" / "financial-reporter-agent.md"


def load_agent_definition(path: str | None = None):
    agent_path = Path(path) if path else AGENT_FILE
    text = agent_path.read_text(encoding="utf-8")

    front_matter = {}
    if text.startswith("---\n"):
        parts = text.split("---\n", 2)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    front_matter[key.strip()] = value.strip()

    body = text.split("---\n", 2)[-1].strip() if text.startswith("---\n") else text.strip()

    return {
        "path": str(agent_path),
        "name": front_matter.get("name", "financial_reporter"),
        "description": front_matter.get("description", ""),
        "model": front_matter.get("model", "sonnet"),
        "permissions": [p.strip() for p in front_matter.get("permissions", "").split(",") if p.strip()],
        "body": body,
    }


def run_agent_from_definition(definition):
    agent = FinancialReporterSubAgent()
    agent.config.name = definition.get("name", agent.config.name)
    agent.config.description = definition.get("description", agent.config.description)
    agent.config.system_prompt = definition.get("body", agent.config.system_prompt)
    return agent.execute()


def run_agent_from_file(path: str | None = None):
    definition = load_agent_definition(path)
    return run_agent_from_definition(definition)
