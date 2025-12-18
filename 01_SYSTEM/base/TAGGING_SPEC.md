# Tagging Spec v1.0 (VO3LK3R)

This spec describes the message format ingested by `src.ingest`.

## Message Format

A message is a UTF-8 text file in an inbox directory:

- Example: `data/inbox/telegram/<message_id>.txt`

The file contains:

1) A first line with hash tags (space-separated)
2) Header lines in `KEY: VALUE` format
3) A blank line
4) A free-form body

Example:

```
#LEGAL #NEW #OUT:PDF
FROM: telegram
CASE_ID: case_123
SUBJECT: Antrag – Unterlagen

Hello body...
```

## Domain Tags

Exactly one domain tag must be present:

- `#LEGAL`, `#CONTENT`, `#PRODUCT`, `#AFF`, `#OPS`, `#FIN`

If the message does not contain exactly one domain tag, ingest marks it as `fail`.

## Action Tags (Registry Writes)

At most one of these action tags may be present:

- `#NEW`, `#UPDATE`, `#CLOSE`

If present, ingest appends a row to the domain register under the active SSOT root:

- `<ssot-root>/registers/legal_cases.csv`
- `<ssot-root>/registers/content_queue.csv`
- `<ssot-root>/registers/products.csv`
- `<ssot-root>/registers/affiliates.csv`

For `#UPDATE` and `#CLOSE`, an explicit `ID:` or `CASE_ID:` header must be present.

## OUT Routing

The key-value tag `#OUT:<MODE>` controls output mode.

Supported modes (current):

- `#OUT:PDF` (also accepts plain `#PDF`)
- `#OUT:ZIP` (also accepts plain `#ZIP`)
- `#OUT:REPORT`
- `#OUT:EXPORT`

## Attachments

Attachment files live next to the message file and are discovered by filename:

- Pattern: `<message_id>__attach_*`

Attachments are recorded in the master manifest:

- `data/outbox/<connector>/<message_id>/response.manifest.json -> context.attachments[]`

Each attachment entry includes:

- `name` (string)
- `exists` (bool)
- `path_rel` (string, relative; privacy-safe)
- `bytes` (int, >0 when exists==true)
- `sha256` (64 lowercase hex chars) when `exists == true`

Optional (debug only):

- `path_abs` (string)
	- Included only when debug paths are enabled (`--debug-paths` or `VO3LK3R_DEBUG_PATHS=1`).
