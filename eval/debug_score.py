import json

# Load query and response
queries = json.load(open("evaluation_queries.json"))
responses = json.load(open("evaluation_responses.json"))

q = queries[0]
r = responses[0]

print("Query:", q["idea_id"], q["title"])
print("Category:", q.get("category"))
print("Status:", q.get("status"))
print("Owner:", q.get("owner"))
print()
print("Expected score:", r["decision"]["score"])

# Use the CORRECT algorithm from generate_eval_responses.py
score = 0

# Category score (direct value)
score += int(q.get("category", 0))
print(f"After category: {score}")

# Detail score (description length / 10)
desc_length = len(q.get("description", ""))
detail_score = min(25, desc_length // 10)
score += detail_score
print(f"After detail: {score} (detail_score={detail_score}, desc_len={desc_length})")

# Ownership score
if q.get("owner"):
    score += 20
else:
    score += 5
print(f"After ownership: {score}")

# Status score
status = q.get("status", "").lower()
if status == "reviewed":
    score += 10
elif status == "analyzed":
    score += 7
elif status == "drafted":
    score += 5
else:
    score += 3
print(f"After status: {score}")

# Market factors
conversion = q.get("conversion_rate", 0)
traffic = q.get("traffic_monthly", 0)
risk = q.get("risk", 5)

market_score = min(15, max(0, int(conversion * 100 + traffic / 200 - risk)))
score += market_score
print(f"After market: {score} (market_score={market_score})")

final = min(100, max(0, score))
print(f"\nFinal score: {final}")
print(f"Match? {final == r['decision']['score']}")
