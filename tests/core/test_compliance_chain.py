from __future__ import annotations

from src.compliance.chain import build_chain


def test_build_chain_handles_non_dict_inventory():
    out = build_chain(inventory_obj=None, case_id="C1")
    assert out["metadata"]["case_id"] == "C1"
    assert out["metadata"]["total_blocks"] == 2
    assert out["chain"][1]["transactions"][0]["details"]["inventory_summary"]["entries_count"] == 0


def test_build_chain_handles_non_list_entries_and_non_string_case_id():
    out = build_chain(inventory_obj={"entries": "bad", "version": 1}, case_id=123)
    assert out["metadata"]["case_id"] == "123"
    details = out["chain"][1]["transactions"][0]["details"]
    assert details["inventory_summary"]["entries_count"] == 0
    assert len(out["chain"][1]["transactions"][0]["tx_id"]) == 16
