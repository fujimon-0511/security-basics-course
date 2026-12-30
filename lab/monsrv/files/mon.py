#!/usr/bin/env python3
"""第10回：ログと監視の練習用の道具（入れ物の中だけで動く。外へは何も送らない）。
使い方: mon.py init | show 名前 | merge [IP] | conf | set キー 値 | demo | scan | detect 回数 分 | chain make|verify [控えたハッシュ]|edit 行番号
detect の数え方：同じ送信元の失敗が、直前の失敗から M 分を超えて空いたら「別の連続」。同じ連続の間は1回だけ通知する。
"""
import hashlib
import os
import re
import sys
from datetime import datetime, timedelta, timezone

SAMPLE = "/opt/monlab/sample"
W = "/work"
CONF = W + "/etc/logger.conf"
APPLOG = W + "/logs/app.log"
WEEK = W + "/data/auth-week.log"
ALERTS = W + "/alerts/alerts.txt"
CHAIN_DIR = W + "/chain"
JST = timezone(timedelta(hours=9))

CHOICES = {
    "log_password": ["yes", "no"],
    "log_session_id": ["full", "hashed", "none"],
    "log_card": ["full", "last4", "none"],
    "log_url_query": ["full", "masked"],
}
WEAK = {"log_password": "yes", "log_session_id": "full", "log_card": "full", "log_url_query": "full"}
FILES = {"auth": SAMPLE + "/auth.log", "web": SAMPLE + "/web.log", "week": WEEK, "app": APPLOG}


def say(msg):
    print(msg)


def die(msg):
    print(msg)
    sys.exit(1)


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def write_conf(d):
    with open(CONF, "w", encoding="utf-8") as f:
        for k in CHOICES:
            f.write("%s %s\n" % (k, d[k]))


def read_conf():
    d = dict(WEAK)
    if os.path.exists(CONF):
        for ln in read_lines(CONF):
            p = ln.split()
            if len(p) == 2 and p[0] in CHOICES:
                d[p[0]] = p[1]
    return d


# ---------- 起動時：設定と1週間分の架空ログ ----------
def make_week():
    def ts(day, h, m, s=0):
        return datetime(2026, 11, day, h, m, s, tzinfo=JST)

    ev = []  # (時刻, 行の中身)

    def add(t, user, src, ok, reason="bad_password"):
        tail = "result=ok" if ok else "result=fail reason=" + reason
        ev.append((t, "login user=%s src=%s %s" % (user, src, tail)))

    for day in range(2, 9):
        add(ts(day, 8, 50 + day % 5, 11 + day), "alice", "198.51.100.7", True)
        add(ts(day, 9, 1 + day, 30), "bob", "198.51.100.21", True)
        add(ts(day, 9, 40 + day, 5), "carol", "198.51.100.33", True)
        add(ts(day, 10, 5, day), "admin", "192.0.2.10", True)
        add(ts(day, 12, 10 + day, 50), "dave", "192.0.2.30", True)
    # 打ち間違い（本物の攻撃ではない）
    for s in (10, 30, 50):
        add(ts(3, 8, 55, s), "alice", "198.51.100.7", False)
    add(ts(3, 8, 56, 5), "alice", "198.51.100.7", True)
    for h in ((13, 2, 0), (13, 3, 10), (13, 4, 20), (13, 5, 0)):
        add(ts(4, *h), "bob", "198.51.100.21", False)
    add(ts(4, 13, 5, 40), "bob", "198.51.100.21", True)
    for s in (0, 25, 50):
        add(ts(5, 17, 40, s), "dave", "192.0.2.30", False)
    add(ts(5, 17, 41, 10), "dave", "192.0.2.30", True)
    # 速い試行（9回・約1分）と遅い試行（10分おきに12回）
    names = ["admin", "root", "admin", "test"]
    for i in range(9):
        add(ts(6, 3, 10, 41) + timedelta(seconds=8 * i), names[i % 4], "203.0.113.50", False)
    names = ["admin", "root", "guest", "test"]
    for i in range(12):
        add(ts(7, 1, 0, 0) + timedelta(minutes=10 * i), names[i % 4], "203.0.113.77", False)
    ev.sort(key=lambda e: e[0])
    with open(WEEK, "w", encoding="utf-8") as f:
        for t, body in ev:
            f.write("%s %s\n" % (t.isoformat(), body))


def cmd_init():
    write_conf(WEAK)
    make_week()
    for p in (APPLOG, ALERTS):
        if os.path.exists(p):
            os.remove(p)


# ---------- 読む ----------
def cmd_show(name):
    if name not in ("auth", "web", "week"):
        die("使い方: mon show auth|web|week")
    for i, ln in enumerate(read_lines(FILES[name]), 1):
        print("%3d  %s" % (i, ln))


def parse_ts(s):
    return datetime.fromisoformat(s).astimezone(timezone.utc)


def cmd_merge(ip):
    if ip and not re.fullmatch(r"[0-9.]{7,15}", ip):
        die("使い方: mon merge [IPアドレス]（例：mon merge 203.0.113.50）")
    rows = []
    for name in ("auth", "web"):
        for i, ln in enumerate(read_lines(FILES[name]), 1):
            t, rest = ln.split(" ", 1)
            if ip and ("src=" + ip + " ") not in (rest + " "):
                continue
            rows.append((parse_ts(t), "%s:%d" % (name, i), rest))
    rows.sort(key=lambda r: r[0])
    print("UTC の時刻順（auth は +09:00 を UTC に直しています）：")
    for t, ref, rest in rows:
        print("%s  %-8s %s" % (t.strftime("%Y-%m-%d %H:%M:%SZ"), ref, rest))
    print("合計 %d 行" % len(rows))


# ---------- 残してはいけない情報 ----------
def cmd_conf():
    d = read_conf()
    print("ログの出力設定（%s）：" % CONF)
    for k in CHOICES:
        print("  %-15s %-7s （選べる値：%s）" % (k, d[k], " / ".join(CHOICES[k])))


def cmd_set(k, v):
    if k not in CHOICES:
        die("キーは次のどれかです：" + "、".join(CHOICES))
    if v not in CHOICES[k]:
        die("%s に選べる値は %s です（変更していません）" % (k, " / ".join(CHOICES[k])))
    d = read_conf()
    d[k] = v
    write_conf(d)
    print("%s を %s にしました。ログを作り直すには mon demo を実行します" % (k, v))


REQS = [
    ("10:00:01", "login", "alice", "198.51.100.7", "ok", "/login", {"password": "Sample-Pass-123", "sid": "3f9a0c5be1d24a7f8b6c1e0d9a4f7b23"}),
    ("10:00:40", "login", "bob", "198.51.100.21", "fail", "/login", {"password": "wrong-pass-77"}),
    ("10:02:10", "page", "alice", "198.51.100.7", "200", "/orders", {"sid": "3f9a0c5be1d24a7f8b6c1e0d9a4f7b23"}),
    ("10:03:05", "checkout", "alice", "198.51.100.7", "200", "/checkout", {"card": "4111111111111111", "sid": "3f9a0c5be1d24a7f8b6c1e0d9a4f7b23"}),
    ("10:05:30", "page", "-", "198.51.100.33", "200", "/reset?token=9d8c7b6a5f4e3d2c", {}),
]


def cmd_demo():
    d = read_conf()
    out = []
    for t, ev, user, src, res, path, x in REQS:
        if d["log_url_query"] == "masked":
            path = re.sub(r"(token)=[^&\s]+", r"\1=***", path)
        s = "2026-11-05T%s+09:00 event=%s user=%s src=%s result=%s path=%s" % (t, ev, user, src, res, path)
        if "password" in x and d["log_password"] == "yes":
            s += " password=" + x["password"]
        if "sid" in x:
            if d["log_session_id"] == "full":
                s += " sid=" + x["sid"]
            elif d["log_session_id"] == "hashed":
                s += " sid_hash=" + hashlib.sha256(x["sid"].encode()).hexdigest()[:8]
        if "card" in x:
            if d["log_card"] == "full":
                s += " card=" + x["card"]
            elif d["log_card"] == "last4":
                s += " card=" + "*" * 12 + x["card"][-4:]
        out.append(s)
    with open(APPLOG, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("架空のアプリが5件の操作を処理し、%s に書きました：" % APPLOG)
    for i, ln in enumerate(out, 1):
        print("%3d  %s" % (i, ln))


def luhn(digits):
    s, alt = 0, False
    for ch in reversed(digits):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n * 2 > 9 else n * 2
        s += n
        alt = not alt
    return s % 10 == 0


def cmd_scan():
    if not os.path.exists(APPLOG):
        die("ログがありません。先に mon demo を実行してください")
    lines = read_lines(APPLOG)
    bad = {"パスワード（password=）": [], "セッション ID の全文（sid=）": [], "カード番号の全桁": [], "URL の秘密の値（token= など）": []}
    need = []
    for i, ln in enumerate(lines, 1):
        if re.search(r"\bpassword=", ln):
            bad["パスワード（password=）"].append(i)
        if re.search(r"\bsid=[0-9a-f]{16,}", ln):
            bad["セッション ID の全文（sid=）"].append(i)
        for m in re.finditer(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", ln):
            digits = re.sub(r"\D", "", m.group(0))
            if 13 <= len(digits) <= 19 and luhn(digits):
                bad["カード番号の全桁"].append(i)
                break
        if re.search(r"\b(?:token|secret|api_key)=(?!\*\*\*)[^\s&]+", ln):
            bad["URL の秘密の値（token= など）"].append(i)
        if not all(re.search(p, ln) for p in (r"^\d{4}-\d\d-\d\dT\S+ ", r"\bevent=", r"\buser=", r"\bsrc=", r"\bresult=")):
            need.append(i)
    print("残してはいけない情報の点検（%s・%d 行）：" % (APPLOG, len(lines)))
    for k, v in bad.items():
        print("%s  %s%s" % ("NG" if v else "OK", k, "：行 " + ",".join(map(str, v)) if v else ""))
    print("%s  残すべき項目（時刻・event・user・src・result）%s" % ("NG" if need or not lines else "OK", "：足りない行 " + ",".join(map(str, need)) if need else ""))


# ---------- 検知ルール ----------
def cmd_detect(n_s, m_s):
    if not (n_s.isdigit() and m_s.isdigit()) or not (1 <= int(n_s) <= 100) or not (1 <= int(m_s) <= 1440):
        die("使い方: mon detect 回数 分（回数は1〜100、分は1〜1440。例：mon detect 5 5）")
    n, m = int(n_s), int(m_s)
    win = m * 60
    hist, quiet_since, alerted = {}, {}, set()
    alerts = []
    for ln in read_lines(WEEK):
        t, rest = ln.split(" ", 1)
        if "result=fail" not in rest:
            continue
        kv = dict(p.split("=", 1) for p in rest.split() if "=" in p)
        src, ts = kv["src"], datetime.fromisoformat(t)
        h = hist.setdefault(src, [])
        if h and (ts - h[-1][0]).total_seconds() > win:
            alerted.discard(src)  # しばらく静かだった。次の連続は別の件
        h.append((ts, kv["user"]))
        recent = [x for x in h if (ts - x[0]).total_seconds() <= win]
        hist[src] = recent
        if len(recent) >= n and src not in alerted:
            alerted.add(src)
            alerts.append("%s  src=%s  失敗 %d 回（%d 分以内）  試したユーザー名 %d 種類" % (t, src, len(recent), m, len({u for _, u in recent})))
    os.makedirs(os.path.dirname(ALERTS), exist_ok=True)
    with open(ALERTS, "w", encoding="utf-8") as f:
        f.write("\n".join(alerts) + ("\n" if alerts else ""))
    print("ルール：同じ送信元から、%d 分以内にログイン失敗が %d 回以上 → 通知（対象：1週間分 %s）" % (m, n, WEEK))
    for i, a in enumerate(alerts, 1):
        print("通知 %d  %s" % (i, a))
    print("通知は %d 件です（この画面と %s だけに出しています。外へは送りません）" % (len(alerts), ALERTS))


# ---------- 改ざんに気づく仕組み（余裕があれば） ----------
def chain_hashes(lines):
    h, out = "0" * 64, []
    for ln in lines:
        h = hashlib.sha256((h + ln).encode()).hexdigest()
        out.append(h)
    return out


def cmd_chain(sub, arg):
    copy, hf = CHAIN_DIR + "/auth.copy", CHAIN_DIR + "/auth.hashes"
    if sub == "make":
        lines = read_lines(SAMPLE + "/auth.log")
        with open(copy, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        with open(hf, "w", encoding="utf-8") as f:
            f.write("\n".join(chain_hashes(lines)) + "\n")
        print("ログの写し（%d 行）と、行ごとの『つながったハッシュ』を作りました" % len(lines))
        print("最後のハッシュ（別の場所に控えます）：" + chain_hashes(lines)[-1])
    elif sub == "verify":
        if not (os.path.exists(copy) and os.path.exists(hf)):
            die("先に mon chain make を実行してください")
        now, saved = chain_hashes(read_lines(copy)), read_lines(hf)
        for i, (a, b) in enumerate(zip(now, saved), 1):
            if a != b:
                die("NG  %d 行目から食い違い（%d 行目以降は信用できません）" % (i, i))
        if len(now) != len(saved):
            die("NG  行数が違います（%d 行 → %d 行）" % (len(saved), len(now)))
        if arg and (not now or now[-1] != arg):
            die("NG  最後のハッシュが、控えた値と違います")
        print("OK  すべての行が、記録したハッシュと一致" + ("（控えた最後のハッシュとも一致）" if arg else ""))
    elif sub == "edit":
        if not (os.path.exists(copy) and arg.isdigit()):
            die("使い方: mon chain edit 行番号（先に mon chain make）")
        lines = read_lines(copy)
        k = int(arg)
        if not 1 <= k <= len(lines):
            die("行番号は 1〜%d です" % len(lines))
        new = re.sub(r"src=\S+", "src=192.0.2.10", lines[k - 1])
        if new == lines[k - 1]:
            die("%d 行目はすでに src=192.0.2.10 のため、変わりません（別の行番号で試してください）" % k)
        lines[k - 1] = new
        with open(copy, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("写しの %d 行目の送信元を 192.0.2.10 に書き換えました（練習用の写しだけ。元のログは変わりません）" % k)
    else:
        die("使い方: mon chain make | verify | edit 行番号")


def main():
    a = sys.argv[1:] + ["", "", ""]
    c = a[0]
    if c == "init": cmd_init()
    elif c == "show": cmd_show(a[1])
    elif c == "merge": cmd_merge(a[1])
    elif c == "conf": cmd_conf()
    elif c == "set": cmd_set(a[1], a[2])
    elif c == "demo": cmd_demo()
    elif c == "scan": cmd_scan()
    elif c == "detect": cmd_detect(a[1], a[2])
    elif c == "chain": cmd_chain(a[1], a[2])  # verify の第3引数は、控えておいた最後のハッシュ
    else: die("使い方: mon show|merge|conf|set|demo|scan|detect|chain（詳しくは第10回の手順書）")


main()
