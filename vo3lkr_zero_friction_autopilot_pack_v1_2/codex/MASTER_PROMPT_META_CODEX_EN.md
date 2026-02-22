Integrate v1.2 pack into the repo.
Add tools: decision_bundler, redact_for_public, secret_scan_stub, make_snapshot, one_line_status.
Wire: before B change -> snapshot; before public output -> redaction + publish policy check; before commit/push -> secret scan.
Maintain decision queue jsonl and audit log.
No paid tools; no uploads/publish without explicit approval.
