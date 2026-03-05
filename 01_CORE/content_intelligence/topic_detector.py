from __future__ import annotations

import re
from collections import Counter


TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_]{3,}")
STOPWORDS = {"this", "that", "with", "from", "have", "about", "your", "they", "will", "into", "https", "html"}


def detect_topics(contents: list[dict], top_n: int = 12) -> dict:
  counter: Counter[str] = Counter()
  for item in contents:
    tokens = [t.lower() for t in TOKEN_RE.findall(item.get("content", ""))]
    for token in tokens:
      if token in STOPWORDS:
        continue
      counter[token] += 1
  topics = [{"topic": k, "count": v} for k, v in counter.most_common(top_n)]
  return {"topics": topics}
