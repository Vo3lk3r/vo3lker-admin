from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.training.lora_orchestrator import LoRATrainer


def _trainer(tmp_path: Path) -> LoRATrainer:
    t = LoRATrainer()
    t.root_dir = tmp_path
    t.audit_file = tmp_path / "registers" / "audit_log.csv"
    t.training_data_dir = tmp_path / "logs" / "training_data"
    t.training_data_dir.mkdir(parents=True, exist_ok=True)
    return t


def test_extract_training_data_rejects_invalid_agent_type(tmp_path: Path):
    t = _trainer(tmp_path)
    assert t.extract_training_data("") == ""


def test_extract_training_data_handles_missing_columns(tmp_path: Path):
    t = _trainer(tmp_path)
    t.audit_file.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"foo": 1}]).to_csv(t.audit_file, index=False)
    assert t.extract_training_data("AgentA") == ""


def test_extract_training_data_writes_jsonl_for_success_rows(tmp_path: Path):
    t = _trainer(tmp_path)
    t.audit_file.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {"result": "SUCCESS", "agent": "AgentA", "input_data": "in1", "output_data": "out1"},
            {"result": "success", "agent": "AgentA", "input_data": "", "output_data": ""},
            {"result": "FAIL", "agent": "AgentA", "input_data": "in2", "output_data": "out2"},
            {"result": "SUCCESS", "agent": "Other", "input_data": "in3", "output_data": "out3"},
        ]
    ).to_csv(t.audit_file, index=False)

    out = t.extract_training_data("AgentA")
    assert out
    lines = Path(out).read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["instruction"] == "Perform task as a AgentA"
