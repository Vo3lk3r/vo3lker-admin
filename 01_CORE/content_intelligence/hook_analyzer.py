from __future__ import annotations

import re


QUESTION_RE = re.compile(r"\?")
EXCLAMATION_RE = re.compile(r"!")
NUMBER_RE = re.compile(r"\b\d+\b")


def analyze_hooks(contents: list[dict]) -> dict:
  hook_scores = []
  for item in contents:
    text = item.get("content", "")[:600]
    score = 0
    score += len(QUESTION_RE.findall(text)) * 10
    score += len(EXCLAMATION_RE.findall(text)) * 6
    score += len(NUMBER_RE.findall(text)) * 4
    hook_scores.append(min(100, score))
  avg = round(sum(hook_scores) / len(hook_scores), 2) if hook_scores else 0.0
  return {"hook_score_average": avg, "per_item_hook_scores": hook_scores}
