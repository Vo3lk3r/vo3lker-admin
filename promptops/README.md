# PromptOps (stdlib-only)

Validate `prompts.json` and build a Markdown + ZIP prompt pack using only the Python standard library.

## Layout
- prompts.json — source prompts
- promptops/ — package
  - validator.py — schema & uniqueness checks
  - packer.py — markdown + zip builder
  - cli.py — simple entrypoint (`validate` / `pack`)
- tests/ — unittest-style tests (pytest-compatible)

## Usage (PowerShell)
```powershell
# Validate
python -m promptops.cli validate --prompts prompts.json

# Pack (writes output/prompt_pack.md + prompt_pack.zip)
python -m promptops.cli pack --prompts prompts.json --out output
```

## Tests
```powershell
python -m pytest
```
