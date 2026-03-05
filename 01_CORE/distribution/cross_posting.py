from __future__ import annotations


def cross_post_content(upload_state: dict) -> dict:
  cross_posts = []
  for item in upload_state.get("uploads", []):
    if item["channel"] == "blog":
      targets = ["linkedin", "x"]
    elif item["channel"] == "newsletter":
      targets = ["blog"]
    else:
      targets = ["blog"]
    cross_posts.append(
      {
        "origin": item["channel"],
        "targets": targets,
        "status": "ready",
      }
    )
  return {"cross_posts": cross_posts, "count": len(cross_posts)}
