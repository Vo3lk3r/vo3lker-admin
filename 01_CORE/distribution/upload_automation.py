from __future__ import annotations


def automate_content_uploads(schedule: dict, repurposed: dict, seo: dict) -> dict:
  uploads = []
  for slot in schedule.get("slots", []):
    channel = slot["channel"]
    payload = repurposed.get("short_post", {}).get("text", "")
    if channel == "blog":
      payload = repurposed.get("long_form", {}).get("body", "")
    elif channel == "newsletter":
      payload = repurposed.get("newsletter", {}).get("preview", "")
    uploads.append(
      {
        "channel": channel,
        "scheduled_at": slot["scheduled_at"],
        "status": "queued",
        "payload_size": len(payload),
        "seo_slug": seo.get("slug"),
      }
    )
  return {"queued_uploads": len(uploads), "uploads": uploads}
