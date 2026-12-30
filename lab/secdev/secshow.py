"""detect-secrets の結果（JSON）を、1件1行に短くして表示する。使い方: detect-secrets scan ... | python secshow.py"""
import json
import sys

res = json.load(sys.stdin)["results"]
n = 0
for fn in sorted(res):
    for r in sorted(res[fn], key=lambda x: x["line_number"]):
        print(f"{fn}:{r['line_number']}  {r['type']}")
        n += 1
print(f"（見つかった数：{n}）")
