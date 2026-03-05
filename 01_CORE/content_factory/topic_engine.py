from __future__ import annotations


def generate_topics(seed: str, count: int = 5) -> list[str]:
  base = [
    f"{seed}: operator playbook",
    f"{seed}: 7-day execution sprint",
    f"{seed}: mistakes that slow growth",
    f"{seed}: automation blueprint",
    f"{seed}: from idea to shipped system",
  ]
  return base[:count]

