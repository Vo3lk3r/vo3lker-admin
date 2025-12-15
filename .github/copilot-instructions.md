# Vo3lk3r Setup Check & PDF Generator — Copilot Instructions

## 0) Mission (Non-Negotiable)
Build on the existing repository. Produce working, testable code with minimal changes.
Prefer explicit, simple solutions over abstraction.

## 1) Project Overview
This Python project does two things:
1) System/setup validation + report generation from text files (reports + optional ZIP)
2) Template-based PDF generation (ReportLab) from JSON templates

## 2) Repository Structure (Contract)
- src/
  - automation.py              # text -> report (+ zip), supports file & folder input
  - vo3lkr_template_pdf.py     # template rendering helpers (ReportLab)
  - make_pdf.py                # PDF CLI/entry used by VS Code Tasks
- templates/                   # JSON templates for PDFs
- data/                        # input text files for automation (default)
- output/                      # automation outputs (reports + zips)
- out/                         # PDF outputs only (timestamped PDFs)
- backup/                      # optional backups (if needed by scripts)
- .vscode/tasks.json           # one-click workflows (PDF tasks)

Do NOT create new top-level folders without explicit instruction.

## 3) Root Discovery & Path Rules
- Always treat project root as: `Path(__file__).resolve().parents[1]`
- All user-facing paths must be relative to project root.
- Always resolve paths via `(root / relative).resolve()`.

## 4) Timestamping Conventions
- Filenames must include timestamp for uniqueness:
  - reports: `%Y-%m-%d_%H%M%S`
  - pdfs:    `%Y-%m-%d_%H-%M-%S` (allowed)
- Metadata uses `.isoformat()`.

## 5) Automation Pipeline Rules (Text → Report → ZIP)
Default behavior:
- `python main.py --input data --out output [--zip]`
- Input may be a single file OR a directory
- Directory scanning rule:
  - default: only `*.txt` in the given directory (non-recursive)
  - DO NOT scan `output/`, `out/`, `backup/`, `.venv/` unless explicitly requested

Encoding:
- Assume UTF-8.
- If a file is not valid UTF-8: SKIP with a clear status message.

Report content must include:
- timestamp
- project root absolute path
- input file absolute path
- output directory
- char count
- line count
- preview (truncate at preview_chars, default 200)

ZIP creation:
- Use `zipfile.ZIP_DEFLATED`.
- ZIP should include only the report file (clean sharing).
- ZIP filename must match report timestamp.

## 6) PDF Pipeline Rules (JSON → ReportLab PDF)
- Templates are JSON in `templates/*.json`.
- Rendering must match JSON structure exactly (no guessing).
- Use ReportLab:
  - canvas, A4, mm units
- Use helper functions for top-down text rendering (consistent leading).
- PDF output directory is `out/` (PDFs only).
- PDF generation should be triggered via VS Code Tasks when available.

## 7) VS Code Workflow Contract
Prefer using `.vscode/tasks.json` tasks (one-click):
- "PDF: Behördenbrief (Template)" is the primary PDF workflow.
Avoid introducing manual-only steps.

## 8) Dependency Rules
- Use `.venv/` environment.
- Do NOT add new dependencies unless explicitly requested.
- If dependencies are needed: update `requirements.txt` and explain why.

## 9) Output Format Contract (When You Answer)
Every code-related response must include:
1) Changed files list (exact paths)
2) Full contents of each changed file (no snippets)
3) Commands to run / test (Windows-friendly)
4) Short bullet list of what changed and why (max 10 bullets)

If a change is large or risky:
- Provide a `.patch` diff as well (optional, but preferred).

## 10) Hard Rules (Never Do)
- Do not rename folders or restructure the project.
- Do not change existing CLI defaults unless asked.
- Do not remove existing functionality.
- Do not invent template fields or silently alter template schemas.
- Do not write placeholder logic or TODOs.

## 11) Examples (Guidance)
- Add Template:
  - create `templates/new.json` based on existing structure
  - add render function in `vo3lkr_template_pdf.py`
  - update PDF entry so task/CLI can select it
- Extend Automation:
  - modify report metadata fields in one place
  - keep backwards compatibility for CLI args
