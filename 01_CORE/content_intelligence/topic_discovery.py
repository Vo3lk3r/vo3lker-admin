from __future__ import annotations

import re
from collections import Counter
from typing import Any

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_]{2,}")
STOPWORDS = {
  "the",
  "and",
  "for",
  "that",
  "this",
  "with",
  "from",
  "your",
  "into",
  "about",
  "are",
  "was",
  "can",
}


def _extract_text(item: dict[str, Any]) -> str:
  return " ".join(
    [
      str(item.get("title", "")),
      str(item.get("hook", "")),
      str(item.get("script", "")),
      str(item.get("description", "")),
    ]
  ).lower()


def detect_topics(content_items: list[dict[str, Any]], top_n: int = 10) -> dict[str, Any]:
  counter: Counter[str] = Counter()
  for item in content_items:
    for token in TOKEN_RE.findall(_extract_text(item)):
      if token in STOPWORDS:
        continue
      counter[token] += 1

  top_topics = [{"topic": token, "mentions": count} for token, count in counter.most_common(top_n)]
  return {
    "top_topics": top_topics,
    "topic_count": len(counter),
  }
