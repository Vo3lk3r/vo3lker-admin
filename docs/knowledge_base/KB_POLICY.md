# Knowledge Base Policy

This policy defines classification, access rules, and handling for knowledge base content under
`docs/knowledge_base`.

## Classification Levels

- public: non-sensitive, general context
- internal: business/internal strategy or non-public docs
- restricted: sensitive or regulated material (e.g., jobcenter)

## Default Rules

- Any path containing `/jobcenter/` is classified as `restricted`
- Any path containing `/book/` is classified as `internal`
- All other paths default to `public`

## Access Rules

- restricted content is only available to allowlisted agents
- agents in the disabled list cannot access KB at all
- PII redaction is applied by default before returning content

## Configuration

Set via environment variables:

- VO3LK3R_KB_CLASSIFICATION
- VO3LK3R_KB_ALLOWLIST_AGENTS
- VO3LK3R_KB_DISABLED_AGENTS
- VO3LK3R_KB_REDACT_PII
- VO3LK3R_KB_MAX_CHARS
