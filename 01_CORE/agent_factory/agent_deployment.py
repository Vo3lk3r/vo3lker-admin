from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path


def deploy_agent(agent_name: str, code_path: Path, deployment_dir: Path) -> dict:
  deployment_dir.mkdir(parents=True, exist_ok=True)
  deployed_code = deployment_dir / f"{agent_name}.py"
  shutil.copy2(code_path, deployed_code)

  manifest = deployment_dir / f"{agent_name}_deployment.json"
  payload = {
    "agent": agent_name,
    "code": str(deployed_code),
    "deployed_at": dt.datetime.now(dt.UTC).isoformat(),
    "status": "deployed",
  }
  manifest.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return payload
