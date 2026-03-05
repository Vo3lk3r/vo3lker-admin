from __future__ import annotations

import math
import re


TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")


class EmbeddingEngine:
  def generate_embeddings(self, text: str) -> dict[str, float]:
    tokens = [x.lower() for x in TOKEN_RE.findall(text or "")]
    if not tokens:
      return {}
    counts: dict[str, float] = {}
    for token in tokens:
      counts[token] = counts.get(token, 0.0) + 1.0
    norm = math.sqrt(sum(x * x for x in counts.values())) or 1.0
    return {k: v / norm for k, v in counts.items()}
