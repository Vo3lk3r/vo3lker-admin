from __future__ import annotations


def synthesize_knowledge(query: str, docs: list[dict], matches: list[dict]) -> dict:
  top = matches[:3]
  selected = {m["doc_id"] for m in top}
  snippets = []
  for doc in docs:
    if doc["id"] not in selected:
      continue
    text = doc.get("content", "")
    snippets.append(text[:220].strip())

  summary = " | ".join(snippets) if snippets else "No relevant knowledge available."
  return {
    "query": query,
    "top_matches": top,
    "summary": summary,
  }
