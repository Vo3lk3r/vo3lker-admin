from __future__ import annotations


def analyze_formats(contents: list[dict]) -> dict:
  formats = {"long_form": 0, "short_form": 0, "listicle_like": 0}
  for item in contents:
    text = item.get("content", "")
    if len(text) > 2500:
      formats["long_form"] += 1
    else:
      formats["short_form"] += 1
    if text.count(".") > 15:
      formats["listicle_like"] += 1
  dominant = max(formats, key=formats.get) if contents else "none"
  return {"formats": formats, "dominant_format": dominant}
