"""pip-audit の結果（JSON）を、同じ ID の重複をまとめて短く表示する。使い方: pip-audit -f json ... | python auditshow.py"""
import json
import sys

deps = json.load(sys.stdin)["dependencies"]
total = 0
vuln_pkgs = 0
for d in deps:
    seen = {}
    for v in d.get("vulns", []):
        seen.setdefault(v["id"], v)
    if not seen:
        continue
    vuln_pkgs += 1
    for vid, v in sorted(seen.items()):
        cve = next((a for a in v.get("aliases", []) if a.startswith("CVE-")), "")
        fix = ",".join(v.get("fix_versions", [])) or "なし"
        print(f"{d['name']:13} {d['version']:8} {vid:18} {cve:16} 直る版：{fix}")
        total += 1
print(f"（点検した部品：{len(deps)}／指摘のある部品：{vuln_pkgs}／指摘の ID：{total}）")
