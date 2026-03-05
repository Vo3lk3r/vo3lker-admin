from __future__ import annotations

from collections import Counter
from typing import Any


def _hook_style(text: str) -> str:
  lowered = text.lower()
  if "how" in lowered or "step" in lowered:
    return "how_to"
  if "i " in lowered or "my " in lowered:
    return "personal_story"
  if any(char.isdigit() for char in text):
    return "listicle"
  return "bold_claim"


def analyze_hooks(content_items: list[dict[str, Any]]) -> dict[str, Any]:
  styles: Counter[str] = Counter()
  scored_hooks: list[dict[str, Any]] = []

  for item in content_items:
    hook = str(item.get("hook") or item.get("title") or "")
    style = _hook_style(hook)
    styles[style] += 1

    views = float(item.get("views", 0))
    shares = float(item.get("shares", 0))
    hook_strength = round((shares + 1.0) / (views + 1.0), 4)
    scored_hooks.append(
      {
        "hook": hook,
        "style": style,
        "hook_strength": hook_strength,
      }
    )

  recommended = styles.most_common(1)[0][0] if styles else "bold_claim"
  top_hooks = sorted(scored_hooks, key=lambda x: x["hook_strength"], reverse=True)[:5]
  return {
    "recommended_hook_style": recommended,
    "style_distribution": dict(styles),
    "top_hooks": top_hooks,
  }
