"""
Collect runs from the Workflows API and write runs_raw.jsonl.

Endpoint:
  POST /workflows/{workflow_id}/execute

Auth supported:
- Bearer token: env AUTH_BEARER -> Authorization: Bearer <token>
- API key pair: env X_API_KEY_ID + X_API_KEY_SECRET ->
    x-api-key-id, x-api-key-secret
- Single custom header: env AUTH_HEADER_NAME + AUTH_HEADER_VALUE
"""

import argparse
import json
import os
import time
from collections.abc import Iterable
from typing import Any

import requests


def read_jsonl(path: str) -> Iterable[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def build_headers() -> dict[str, str]:
    h = {"Content-Type": "application/json"}

    bearer = os.environ.get("AUTH_BEARER")
    if bearer:
        h["Authorization"] = f"Bearer {bearer}"

    # Two-header API key auth
    kid = os.environ.get("X_API_KEY_ID")
    ksecret = os.environ.get("X_API_KEY_SECRET")
    if kid and ksecret:
        h["x-api-key-id"] = kid
        h["x-api-key-secret"] = ksecret

    # Optional single header
    name = os.environ.get("AUTH_HEADER_NAME")
    val = os.environ.get("AUTH_HEADER_VALUE")
    if name and val:
        h[name] = val

    return h


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True, help="testcases.jsonl")
    ap.add_argument("--out", dest="out", required=True, help="runs_raw.jsonl")
    ap.add_argument("--workflow-id", default=None, help="Override workflow_id for all testcases")
    ap.add_argument("--api-url", default=os.environ.get("API_URL", "http://127.0.0.1:8000").rstrip("/"))
    ap.add_argument("--user-id", default="eval-bot")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--sleep", type=float, default=0.1)
    ap.add_argument("--no-intermediate", action="store_true", help="Do not request intermediate outputs")
    args = ap.parse_args()

    meta = {"eval": True}
    if not args.no_intermediate:
        meta["return_intermediate"] = True

    with open(args.out, "w", encoding="utf-8") as out:
        for tc in read_jsonl(args.inp):
            workflow_id = args.workflow_id or tc.get("workflow_id") or "wf-001"
            input_text = tc.get("input_text") or tc.get("query") or ""
            url = f"{args.api_url}/workflows/{workflow_id}/execute"
            payload = {
                "workflow_id": workflow_id,
                "input_text": input_text,
                "user_id": args.user_id,
                "timeout_seconds": args.timeout,
                "metadata": meta,
            }
            r = requests.post(url, headers=build_headers(), json=payload, timeout=args.timeout + 30)
            if r.status_code in (401, 403):
                raise RuntimeError(
                    f"Auth error {r.status_code} calling {url}. "
                    "Set AUTH_BEARER or X_API_KEY_ID/X_API_KEY_SECRET (or AUTH_HEADER_NAME/VALUE)."
                )
            r.raise_for_status()
            obj = {
                "query_id": tc.get("query_id"),
                "query": input_text,
                "workflow_id": workflow_id,
                "raw_response": r.json(),
                "meta": {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")},
            }
            out.write(json.dumps(obj, ensure_ascii=False) + "\n")
            time.sleep(args.sleep)

    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
