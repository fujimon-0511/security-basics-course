"""クラウドの設定例（架空の JSON）を読むだけの点検。AWS には接続しない。使い方: cloudlint.py ファイル"""
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))


def as_list(v):
    return v if isinstance(v, list) else [v]


def line(ok, name, msg):
    print(f"{'OK' if ok else 'NG'}  {name}：{msg}")


if "Statement" in data:                       # IAM ポリシー or バケットポリシー
    for st in as_list(data["Statement"]):
        name = st.get("Sid", "（Sid なし）")
        acts, res = as_list(st.get("Action", [])), as_list(st.get("Resource", []))
        pr = st.get("Principal")
        public = pr == "*" or (isinstance(pr, dict) and "*" in as_list(pr.get("AWS", [])))
        if st.get("Effect") == "Deny":
            line(True, name, "拒否の規則（TLS でない通信を拒否など）")
        elif public and "Condition" not in st:
            w = [a for a in acts if "Put" in a or "Delete" in a]
            line(False, name, "誰でも（Principal が *）使える" + ("。しかも書き込み・削除を含む" if w else ""))
        elif any(a == "*" or a.endswith(":*") for a in acts) and "*" in res:
            line(False, name, f"操作 {acts} が広く、対象（Resource）が全部（*）")
        elif any(a.startswith("iam:") and a.endswith("*") for a in acts):
            line(False, name, "権限の管理そのものを許可している")
        else:
            line(True, name, "操作と対象が絞られている")
elif "IpPermissions" in data:                 # セキュリティグループ
    for i, p in enumerate(data["IpPermissions"], 1):
        a, b = p.get("FromPort", 0), p.get("ToPort", 65535)   # IpProtocol が -1（すべて）のときはポートの指定がない
        port = "すべての" if p.get("IpProtocol") == "-1" else (f"{a}" if a == b else f"{a}-{b}")
        ranges = [(r["CidrIp"], r) for r in p.get("IpRanges", [])] + [(r["CidrIpv6"], r) for r in p.get("Ipv6Ranges", [])]
        for cidr, r in ranges:
            world = cidr in ("0.0.0.0/0", "::/0")
            mgmt = any(a <= x <= b for x in (22, 3389, 3306, 5432, 6379))
            desc = f"（説明：{r['Description']}）" if r.get("Description") else ""
            if world and (mgmt or b - a > 100):
                line(False, f"規則{i}", f"{port}番を世界中（{cidr}）に開けている{desc}")
            else:
                line(True, f"規則{i}", f"{port}番を {cidr} に許可{desc}")
        for g in p.get("UserIdGroupPairs", []):
            line(True, f"規則{i}", f"{port}番を別のセキュリティグループ（{g['GroupId']}）だけに許可")
else:
    print("知らない形式のファイルです")
