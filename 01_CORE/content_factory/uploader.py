from __future__ import annotations

from pathlib import Path


def upload_content(video_path: Path, thumbnail_path: Path, metadata: dict, platform: str = "youtube") -> dict:
  # Stub uploader for safe local operation.
  return {
    "platform": platform,
    "video_path": str(video_path),
    "thumbnail_path": str(thumbnail_path),
    "title": metadata.get("title", ""),
    "upload_status": "simulated_success",
    "content_id": f"{platform}_{video_path.stem}",
  }

