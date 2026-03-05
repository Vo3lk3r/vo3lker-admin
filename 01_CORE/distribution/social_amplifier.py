from __future__ import annotations


def amplify_social_reach(cross_posts: dict) -> dict:
  plays = []
  for item in cross_posts.get("cross_posts", []):
    for target in item.get("targets", []):
      plays.append(
        {
          "channel": target,
          "action": "boost",
          "origin": item.get("origin"),
        }
      )
  return {"amplification_actions": len(plays), "plays": plays}
