#!/usr/bin/env python3
"""第12回：事故対応の総合演習の道具（入れ物の中だけで動く。外へは何も送らない）。
使い方: inc.py who | trace IP | evidence | verify | contain block IP|lock 名前|undo|unlock 名前|status | recover | report
ログは架空の事故のもの（原本は読み取り専用）。封じ込めは、この入れ物の中の記録だけを変える練習で、練習アプリや PC には何もしない。
"""
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone

SRC = "/opt/inclab/sample"
W = "/work"
EV = W + "/evidence"
ST = W + "/state"
JST = timezone(timedelta(hours=9))
FILES = ["auth.log", "web.log"]
OWN = {"alice": "1", "bob": "2", "carol": "3", "dave": "4"}  # 利用者名と user_id（架空）
OFFICE = "192.0.2."  # 社内（文書用の範囲）


def die(msg):
    print(msg)
    sys.exit(1)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def nlines(p):
    return len(open(p, encoding="utf-8").read().splitlines())


def events():
    ev = []
    for fn in FILES:
        for i, line in enumerate(open(SRC + "/" + fn, encoding="utf-8").read().splitlines(), 1):
            t = line.split(" ", 1)[0]
            dt = datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(JST)
            kv = dict(re.findall(r"(\w+)=(\S+)", line))
            ev.append(dict(dt=dt, file=fn, no=i, line=line, src=kv.get("src"), user=kv.get("user"),
                           kv=kv, rest=line.split(" ", 1)[1]))
    ev.sort(key=lambda e: e["dt"])
    return ev


def other_order(e):
    m = re.search(r"GET /orders\?user_id=(\d+)", e["line"])
    return bool(m) and OWN.get(e["user"]) != m.group(1)


def cmd_who():
    ev = events()
    ips = sorted({e["src"] for e in ev})
    print("IP             ログイン失敗  ログイン成功  要求数  他人の注文(成功)  /admin(200)")
    for ip in ips:
        mine = [e for e in ev if e["src"] == ip]
        fail = sum(1 for e in mine if e["file"] == "auth.log" and e["kv"].get("result") == "fail")
        ok = sum(1 for e in mine if e["file"] == "auth.log" and e["kv"].get("result") == "ok" and e["line"].find(" login ") > 0)
        req = sum(1 for e in mine if e["file"] == "web.log")
        oth = [e for e in mine if e["file"] == "web.log" and other_order(e)]
        oth_ok = sum(1 for e in oth if e["kv"].get("status") == "200")
        adm = sum(1 for e in mine if e["file"] == "web.log" and " /admin " in e["line"] + " " and e["kv"].get("status") == "200")
        print("%-15s %8d %12d %8d %8d（%d） %12d" % (ip, fail, ok, req, len(oth), oth_ok, adm))
    print("（時刻は日本時間。auth.log は日本時間、web.log は UTC で書かれているので、そろえて数えています）")


def cmd_trace(ip):
    if not ip:
        die("使い方: ./labctl.sh inc trace IP（IP は inc who の表から選ぶ）")
    ev = [e for e in events() if e["src"] == ip]
    if not ev:
        die("その IP はログに出ていません。inc who の表の IP を、綴りに気をつけて指定してください")
    for e in ev:
        mark = "◆" if (other_order(e) and e["kv"].get("status") == "200") else " "
        what = e["rest"].replace("src=%s " % ip, "")
        print("%s %s  %s:%-2d  %s" % (mark, e["dt"].strftime("%m-%d %H:%M:%S"), e["file"], e["no"], what))
    print("（時刻は日本時間にそろえて表示。◆は、他人の注文の閲覧に成功した要求）")


def cmd_evidence():
    if os.path.exists(EV + "/manifest.txt"):
        die("すでに証拠の控えがあります（上書きしません）。確かめるときは ./labctl.sh inc verify")
    os.makedirs(EV)
    now = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
    rows = []
    for fn in FILES:
        shutil.copyfile(SRC + "/" + fn, EV + "/" + fn)
        os.chmod(EV + "/" + fn, 0o444)
        rows.append((fn, nlines(EV + "/" + fn), sha(EV + "/" + fn)))
    out = ["証拠の控えの記録", "取得した時刻（日本時間）：" + now, "取得した人：担当者A（架空）",
           "方法：原本を読み取り専用で開いて、コピーを取った（原本は変更していない）", ""]
    out += ["%-9s %3d行  SHA-256 %s" % r for r in rows]
    same = all(sha(SRC + "/" + fn) == sha(EV + "/" + fn) for fn in FILES)
    out.append("照合：" + ("原本と控えは一致（取得時に確認）" if same else "原本と控えが一致しません（取り直してください）"))
    open(EV + "/manifest.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
    os.chmod(EV + "/manifest.txt", 0o444)
    print("\n".join(out))
    print("\n控えを取りました。次は ./labctl.sh inc verify")


def cmd_verify():
    mf = EV + "/manifest.txt"
    if not os.path.exists(mf):
        die("まだ証拠の控えがありません。先に ./labctl.sh inc evidence を実行してください")
    rec = {}
    for line in open(mf, encoding="utf-8"):
        m = re.match(r"(\S+)\s+\d+行\s+SHA-256 ([0-9a-f]{64})", line)
        if m:
            rec[m.group(1)] = m.group(2)
    bad = 0
    for fn in FILES:
        c = sha(EV + "/" + fn) == rec.get(fn)
        o = sha(SRC + "/" + fn) == rec.get(fn)
        bad += (not c) + (not o)
        print("%-9s 控え：%s　原本：%s" % (fn, "記録と一致" if c else "不一致", "記録と一致" if o else "不一致"))
    print("結果：" + ("すべて一致（控えは変わっていません）" if not bad else "不一致があります（誰がいつ触ったか確認）"))


def rd(name):
    p = ST + "/" + name
    return [x for x in open(p, encoding="utf-8").read().splitlines() if x] if os.path.exists(p) else []


def wr(name, lines):
    os.makedirs(ST, exist_ok=True)
    open(ST + "/" + name, "w", encoding="utf-8").write("".join(l + "\n" for l in lines))


def now():
    return datetime.now(JST).strftime("%H:%M:%S")


def anomalous_ips():
    ev = events()
    res = set()
    for ip in {e["src"] for e in ev}:
        mine = [e for e in ev if e["src"] == ip]
        fail = sum(1 for e in mine if e["file"] == "auth.log" and e["kv"].get("result") == "fail")
        oth = sum(1 for e in mine if e["file"] == "web.log" and other_order(e) and e["kv"].get("status") == "200")
        adm = sum(1 for e in mine if e["file"] == "web.log" and e["user"] == "-" and " /admin " in e["line"] + " " and e["kv"].get("status") == "200")
        if fail >= 3 or oth or adm:
            res.add(ip)
    return res


def cmd_contain(a):
    sub = a[0] if a else ""
    arg = a[1] if len(a) > 1 else ""
    ips = {e["src"] for e in events()}
    users = {e["user"] for e in events() if e["user"] not in (None, "-")}
    if sub == "block":
        if arg not in ips:
            die("その IP はログに出ていません。inc who の表の IP を指定してください（何も変更していません）")
        if arg.startswith(OFFICE):
            die("%s は社内の IP です。止めると社内の業務に影響します（何も変更していません）" % arg)
        if arg not in anomalous_ips():
            die("%s には、疑う動き（失敗の連続・他人の注文・ログインなしの管理画面）が見つかりません。通常の利用者かもしれないので止めません（何も変更していません。inc who を見直してください）" % arg)
        b = rd("block.txt")
        if any(x.split()[0] == arg for x in b):
            die("%s はすでに遮断しています（何も変更していません）" % arg)
        wr("block.txt", b + ["%s %s" % (arg, now())])
        print("%s からの接続を遮断しました（練習の記録。実際の通信は止めていません）" % arg)
        print("取り消すとき：./labctl.sh inc contain undo")
    elif sub == "lock":
        if arg not in users:
            die("その名前の利用者はログに出ていません（何も変更していません）")
        if arg == "admin":
            die("admin は管理者です。止めると業務が止まるので、この練習では選べません（何も変更していません）")
        bad = anomalous_ips()
        hit = any(e["user"] == arg and e["file"] == "auth.log" and e["kv"].get("result") == "ok" and " login " in e["line"] and e["src"] in bad for e in events())
        if not hit:
            die("%s は、疑う IP からのログイン成功が見つかりません。乗っ取られた利用者ではないので止めません（何も変更していません。inc trace の結果を見直してください）" % arg)
        b = rd("lock.txt")
        if any(x.split()[0] == arg for x in b):
            die("%s はすでにロックしています（何も変更していません）" % arg)
        wr("lock.txt", b + ["%s %s" % (arg, now())])
        print("%s のログインを止め、いまのログイン状態も無効にしました（練習の記録）" % arg)
        print("本人に連絡し、パスワードを変えてもらってから外します（inc recover の中で外します）")
    elif sub == "undo":
        kind = arg or "ip"
        name = "lock.txt" if kind == "lock" else "block.txt"
        if kind not in ("ip", "lock"):
            die("使い方: ./labctl.sh inc contain undo [ip|lock]（ip は遮断、lock はロックの取り消し）")
        b = rd(name)
        if not b:
            die("取り消せるものがありません（何も変更していません）")
        wr(name, b[:-1])
        print("直前の%s（%s）を取り消しました" % ("ロック" if kind == "lock" else "遮断", b[-1].split()[0]))
    elif sub == "unlock":
        die("ロックを外すのは復旧のときです。./labctl.sh inc recover を実行してください")
    elif sub == "status":
        b, l = rd("block.txt"), rd("lock.txt")
        print("遮断した IP：" + (", ".join(x.split()[0] for x in b) if b else "なし"))
        print("ロックした利用者：" + (", ".join(x.split()[0] for x in l) if l else "なし"))
        print("証拠の控え：" + ("あり" if os.path.exists(EV + "/manifest.txt") else "なし"))
    else:
        die("使い方: ./labctl.sh inc contain block IP | lock 名前 | undo [ip|lock] | status")


def cmd_markfixed(v):
    wr("fixed.txt", ["1"] if v == "1" else [])


def cmd_recover():
    if os.path.exists(ST + "/recovered.txt"):
        if not rd("fixed.txt"):
            die("復旧の手順は終えていますが、いまは弱点が戻っています（練習アプリを確認）。直して ./labctl.sh inc fixcheck で確かめてから、もう一度実行してください")
        die("すでに復旧の手順を終えています（何も変更していません）")
    miss = []
    if not os.path.exists(EV + "/manifest.txt"):
        miss.append("証拠の控え（inc evidence）")
    if not rd("block.txt"):
        miss.append("攻撃元の遮断（inc contain block）")
    if not rd("lock.txt"):
        miss.append("乗っ取られた利用者のロック（inc contain lock）")
    if not rd("fixed.txt"):
        miss.append("弱点を直して確かめること（inc fixcheck で『すべて対応済み』）")
    if miss:
        print("まだ復旧できません。足りないもの：")
        for m in miss:
            print("  - " + m)
        sys.exit(1)
    l = rd("lock.txt")
    wr("lock.txt", [])
    wr("recovered.txt", [now()])
    print("復旧の条件がそろいました。")
    print("  1. 本人確認のうえ、パスワードを変更してもらった（想定）")
    print("  2. %s のロックを外しました" % ", ".join(x.split()[0] for x in l))
    print("  3. 遮断は残します（期間を決めて見直す）")
    print("  4. 直したあとの動作確認（./labctl.sh check）は、すべて OK のはず")
    print("次は ./labctl.sh inc report")


def cmd_report():
    ev = events()
    a = [e for e in ev if e["src"] == "203.0.113.77"]
    first = a[0]["dt"].strftime("%m-%d %H:%M:%S")
    last = a[-1]["dt"].strftime("%H:%M:%S")
    fails = sum(1 for e in a if e["kv"].get("result") == "fail")
    seen = sorted({re.search(r"user_id=(\d+)", e["line"]).group(1) for e in a if other_order(e) and e["kv"].get("status") == "200"})
    b, l = rd("block.txt"), rd("lock.txt")
    done = lambda ok: "実施済み" if ok else "未実施"
    rec = os.path.exists(ST + "/recovered.txt")
    recs = ("実施済み" if rd("fixed.txt") else "要再確認（いまは弱点が戻っています）") if rec else "未実施"
    hs = ""
    if os.path.exists(EV + "/manifest.txt"):
        hs = " ".join("%s=%s…" % (f, sha(EV + "/" + f)[:12]) for f in FILES)
    print("============ 事故報告書（ひな形・まなびストア）============")
    print("【1 概要】")
    print("  発生：%s ごろ〜%s（日本時間。ログで確認できた範囲）" % (first, last))
    print("  発覚：11-17 09:05（監視の通知。発生から約7時間後）")
    print("  攻撃元の IP：203.0.113.77　乗っ取られた利用者：bob（ログイン失敗 %d 回のあとに成功）" % fails)
    print("【2 影響】")
    print("  他人の注文を見られた利用者の user_id：%s（%d 人分）" % (", ".join(seen), len(seen)))
    print("  管理画面が未ログインで見られた：2 回")
    print("  ※注文に氏名・住所・電話番号が含まれる設定（架空）")
    print("【3 対応の記録】")
    print("  証拠の保全：%s　%s" % (done(bool(hs)), hs))
    print("  遮断：%s　ロック：%s　弱点の修正：%s　復旧：%s" % (
        done(bool(b)), done(bool(l) or rec), done(bool(rd("fixed.txt"))), recs))
    print("【4 原因】弱点：（選ぶ⑤）＿＿＿　背景の仕組みの不足：（書く①）＿＿＿")
    print("【5 報告・連絡】（選ぶ⑥。要る・任意・不要）")
    print("  社内の責任者：＿　個人情報保護委員会：＿　警察：＿　IPA・JPCERT/CC：＿　本人への通知：＿")
    print("【6 再発防止】（書く②）＿＿＿")
    print("【7 振り返りで直す仕組み】（余裕があれば・書く③）＿＿＿")
    print("※遮断・ロックなどの時刻は、実行した時刻（毎回違います）")


def main():
    a = sys.argv[1:]
    c = a[0] if a else ""
    if c == "who":
        cmd_who()
    elif c == "trace":
        cmd_trace(a[1] if len(a) > 1 else "")
    elif c == "evidence":
        cmd_evidence()
    elif c == "verify":
        cmd_verify()
    elif c == "contain":
        cmd_contain(a[1:])
    elif c == "markfixed":
        cmd_markfixed(a[1] if len(a) > 1 else "0")
    elif c == "recover":
        cmd_recover()
    elif c == "report":
        cmd_report()
    else:
        die("使い方: inc.py who | trace IP | evidence | verify | contain … | recover | report")


if __name__ == "__main__":
    main()
