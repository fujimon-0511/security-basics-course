"""CycloneDX 形式の SBOM（JSON）を読んで、部品の一覧を短く表示する。使い方: python sbomshow.py < sbom.json"""
import json
import sys

d = json.load(sys.stdin)
comps = d.get("components", [])
print(f"形式：{d.get('bomFormat')} {d.get('specVersion')}／部品の数：{len(comps)}")
for c in sorted(comps, key=lambda x: x["name"].lower()):
    print(f"  {c['name']:14} {c.get('version', '?'):8} {c.get('purl', '')}")
