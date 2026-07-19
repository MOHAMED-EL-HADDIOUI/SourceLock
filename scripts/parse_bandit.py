import json

with open("bandit_report.json") as f:
    r = json.load(f)

results = r.get("results", [])
metrics = r.get("metrics", {}).get("_totals", {})

print(f"Bandit Security Scan Results")
print(f"=" * 50)
print(f"Total issues: {len(results)}")
print(f"High: {metrics.get('SEVERITY.HIGH', 0)}")
print(f"Medium: {metrics.get('SEVERITY.MEDIUM', 0)}")
print(f"Low: {metrics.get('SEVERITY.LOW', 0)}")
print()

for i in results:
    print(f"  [{i['issue_severity']}] {i['issue_text']}")
    print(f"    File: {i['filename']}:{i['line_number']}")
    print(f"    Confidence: {i['issue_confidence']}")
    print()
