import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "GLOBAL_WORK_INSTRUCTION.md",
    "TASK_TEMPLATE.md",
    "AGENTS.md",
    ".codex/INSTRUCTIONS.md",
]


def main() -> int:
    missing = [p for p in REQUIRED_FILES if not (ROOT / p).exists()]
    if missing:
        print("MISSING REQUIRED FILES:")
        for m in missing:
            print(f"- {m}")
        return 1

    gwi = (ROOT / "GLOBAL_WORK_INSTRUCTION.md").read_text(encoding="utf-8", errors="ignore")
    markers = [
        "SCAN → PLAN → EXECUTE → VALIDATE → LOG → REPEAT",
        "AI CONSTITUTION",
        "SYSTEM GUARDIAN",
        "MONETARISIERUNGS-GOVERNANCE",
    ]
    for mk in markers:
        if mk not in gwi:
            print(f"WARNING: Marker not found in GLOBAL_WORK_INSTRUCTION.md: {mk}")

    print("OK: Governance files present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
