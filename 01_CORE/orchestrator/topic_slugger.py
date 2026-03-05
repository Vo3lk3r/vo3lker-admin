from __future__ import annotations

import re


def slugify_topic(topic: str) -> str:
    value = str(topic or "").strip().lower()
    value = value.replace("/", "-").replace("\\", "-").replace(" ", "-")
    value = re.sub(r"[^a-z0-9-]+", "", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or "topic"


if __name__ == "__main__":
    import sys

    print(slugify_topic(" ".join(sys.argv[1:])))
