from __future__ import annotations

from typing import Any


def fetch_video_titles(video_urls: list[str]) -> tuple[dict[str, str], list[str]]:
    """Best-effort yt-dlp metadata fetch.

    Returns:
    - mapping: {video_url: title}
    - errors: list of short error markers
    """
    try:
        from yt_dlp import YoutubeDL  # type: ignore
    except Exception:
        return {}, ["yt_dlp_missing"]

    opts: dict[str, Any] = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": False,
        "nocheckcertificate": True,
    }
    out: dict[str, str] = {}
    errors: list[str] = []
    with YoutubeDL(opts) as ydl:
        for url in video_urls:
            try:
                info = ydl.extract_info(url, download=False)
                title = str((info or {}).get("title", "")).strip()
                if title:
                    out[url] = title
                else:
                    errors.append("empty_title")
            except Exception:
                errors.append("fetch_failed")
    return out, errors
