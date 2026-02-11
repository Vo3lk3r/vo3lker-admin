#!/usr/bin/env python3
"""Export the FastAPI OpenAPI schema to a tracked artifact path."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Export OpenAPI schema for Control API")
    parser.add_argument(
        "--output",
        default="docs/api/control_api_openapi.json",
        help="Output path for exported OpenAPI JSON",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from src.ui.api import app

    output_path = root / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"OK: wrote {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
