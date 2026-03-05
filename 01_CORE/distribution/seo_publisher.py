from __future__ import annotations

import re


def optimize_seo_metadata(content: dict) -> dict:
  title = content.get("title", "VO3LK3R Update")
  body = content.get("body", "")
  words = re.findall(r"[a-zA-Z0-9_]+", f"{title} {body}".lower())
  keywords = sorted(set(words))[:10]
  meta_description = (body[:150] + "...") if len(body) > 150 else body
  slug = "-".join(re.findall(r"[a-zA-Z0-9]+", title.lower()))[:80]
  return {
    "title": title[:60],
    "meta_description": meta_description,
    "keywords": keywords,
    "slug": slug or "vo3lkr-update",
  }
