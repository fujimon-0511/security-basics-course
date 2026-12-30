"""ファイアウォール規則（iptables-save 形式）を読むだけの点検。規則を適用はしない。使い方: fwcheck.py ファイル"""
import sys

RISKY = {22: "SSH（管理用）", 3306: "MySQL（データベース）", 5432: "PostgreSQL（データベース）",
         3389: "リモートデスクトップ（管理用）", 6379: "Redis", 9000: "管理画面"}
path = sys.argv[1]
policy = None
rules = []
for no, line in enumerate(open(path, encoding="utf-8"), 1):
    s = line.strip()
    if s.startswith(":INPUT"):
        policy = s.split()[1]
    elif s.startswith("-A INPUT"):
        rules.append((no, s))
print(f"INPUT（入ってくる通信）の既定：{policy}")
print("  OK  既定が DROP（書いていない通信は捨てる）" if policy == "DROP"
      else "  NG  既定が ACCEPT（書いていない通信は通す）。以下の許可の規則は、ほぼ意味を持たない")
for no, s in rules:
    t = s.split()
    src = t[t.index("-s") + 1] if "-s" in t else "全部（0.0.0.0/0）"
    dport = int(t[t.index("--dport") + 1]) if "--dport" in t else None
    tail = f"{no}行  {s}"
    if "ACCEPT" not in t:
        continue
    if dport in RISKY and src.startswith("全部"):
        print(f"  NG  {tail}\n        → {RISKY[dport]}を、世界中（0.0.0.0/0）に開けている")
    elif dport is None and "-i" not in t and "--ctstate" not in t:
        print(f"  NG  {tail}\n        → ポートを絞らない許可（すべての通信を通す）")
    else:
        print(f"  OK  {tail}")
