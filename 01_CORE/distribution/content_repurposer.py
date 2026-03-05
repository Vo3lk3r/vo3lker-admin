from __future__ import annotations


def repurpose_content(content: dict) -> dict:
  title = content.get("title", "Untitled")
  body = content.get("body", "")
  return {
    "long_form": {"title": title, "body": body},
    "short_post": {"text": f"{title}: {body[:220]}"},
    "thread": {"parts": [body[i:i + 240] for i in range(0, min(len(body), 720), 240)] or [title]},
    "newsletter": {"subject": title, "preview": body[:300]},
  }
