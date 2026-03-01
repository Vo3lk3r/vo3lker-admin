#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _load_description(args: argparse.Namespace) -> str:
    if args.description_file:
        return Path(args.description_file).read_text(encoding="utf-8")
    return args.description or ""


def _sanitize_description(text: str) -> tuple[str, bool]:
    marker = "[AFFILIATE_LINK]"
    if marker in text:
        safe = text.replace(marker, "Link folgt nach finaler Freigabe.")
        return safe, True
    return text, False


def _require_env(name: str) -> str:
    import os

    val = (os.environ.get(name) or "").strip()
    if not val:
        raise RuntimeError(f"Fehlende Umgebungsvariable: {name}")
    return val


def _build_client():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except Exception as exc:
        raise RuntimeError(
            "Google API Bibliotheken fehlen. Installiere: google-api-python-client google-auth google-auth-httplib2"
        ) from exc

    client_id = _require_env("YOUTUBE_CLIENT_ID")
    client_secret = _require_env("YOUTUBE_CLIENT_SECRET")
    refresh_token = _require_env("YOUTUBE_REFRESH_TOKEN")
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    return build, MediaFileUpload, creds


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Einmaliger YouTube Upload (controlled).")
    ap.add_argument("--package-id", required=True)
    ap.add_argument("--video-file", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--description", default="")
    ap.add_argument("--description-file", default="")
    ap.add_argument("--thumbnail-file", default="")
    ap.add_argument("--tags", default="")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    ap.add_argument("--execute", action="store_true", help="Ohne --execute nur Dry-Run.")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    if args.package_id != "RQ-001":
        print("Abbruch: Dieses Tool ist nur fuer RQ-001 freigegeben.", file=sys.stderr)
        return 3

    video_path = Path(args.video_file)
    if not video_path.exists() or not video_path.is_file():
        print(f"Abbruch: Videodatei nicht gefunden: {video_path}", file=sys.stderr)
        return 4
    thumbnail_path = Path(args.thumbnail_file) if args.thumbnail_file else None
    if thumbnail_path and (not thumbnail_path.exists() or not thumbnail_path.is_file()):
        print(f"Abbruch: Thumbnail-Datei nicht gefunden: {thumbnail_path}", file=sys.stderr)
        return 8

    desc_raw = _load_description(args)
    description, had_marker = _sanitize_description(desc_raw)
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]

    payload = {
        "package_id": args.package_id,
        "video_file": str(video_path),
        "title": args.title,
        "thumbnail_file": str(thumbnail_path) if thumbnail_path else "",
        "description_marker_replaced": had_marker,
        "tags": tags,
        "privacy": args.privacy,
        "mode": "execute" if args.execute else "dry_run",
    }

    if not args.execute:
        print("Dry-Run erfolgreich. Kein Upload ausgefuehrt.")
        print(json.dumps(payload, ensure_ascii=False))
        return 0

    try:
        build, media_upload_cls, creds = _build_client()
    except Exception as exc:
        print(f"Abbruch vor Upload: {exc}", file=sys.stderr)
        return 5

    try:
        youtube = build("youtube", "v3", credentials=creds)
        request = youtube.videos().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": args.title,
                    "description": description,
                    "tags": tags,
                    "categoryId": "27",
                },
                "status": {"privacyStatus": args.privacy},
            },
            media_body=media_upload_cls(str(video_path), resumable=True),
        )
        response = request.execute()
        vid = str(response.get("id", "")).strip()
        if vid and thumbnail_path:
            youtube.thumbnails().set(
                videoId=vid,
                media_body=media_upload_cls(str(thumbnail_path), resumable=False),
            ).execute()
    except Exception as exc:
        print(f"Upload fehlgeschlagen: {exc}", file=sys.stderr)
        return 6

    vid = str(response.get("id", "")).strip()
    if not vid:
        print("Upload abgeschlossen, aber Video-ID fehlt.", file=sys.stderr)
        return 7

    result = {
        "status": "published",
        "package_id": args.package_id,
        "video_id": vid,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "privacy": args.privacy,
    }
    print("Upload erfolgreich.")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
