#!/usr/bin/env python3
"""第11回：パッチ適用の練習用の道具（入れ物の中だけで動く。外へは何も送らない）。
使い方: pat.py init | assets | feed | match | notes | check | backup | update 版 | rollback [all|program] | status
小さな在庫サービス（版 1.0／1.1／1.2）は、この講座が書いた無害なプログラム。check は、その場で127.0.0.1の中だけに起動して試し、すぐ止める。
"""
import filecmp
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

REL = "/opt/patlab/releases"
W = "/work"
CUR = W + "/svc/current"
DATA = W + "/svc/data/items.json"
BK = W + "/backup"
PORT = 5055
VERS = ["1.0", "1.1", "1.2"]

ASSETS = [
    ("A1", "通販サイト", "みなと Web", "1.4.1", "外部公開", "高", "2027-06-30"),
    ("A2", "管理画面", "みなと Web", "1.4.1", "社内のみ", "高", "2027-06-30"),
    ("A3", "社内ファイル共有", "ひので Share", "2.1.1", "社内のみ", "中", "2027-03-31"),
    ("A4", "予約フォーム", "ふうりん Form", "3.0.0", "外部公開", "中", "2028-03-31"),
    ("A5", "勤怠ツール", "ふうりん Form", "3.0.0", "社内のみ", "低", "2028-03-31"),
    ("A6", "見積システム", "くらげ DB", "5.7", "社内のみ", "中", "2026-10-31"),
]
# 練習-番号, 部品, 影響する版の範囲(下, 上), 基本点, 悪用の確認, 修正版, 回避策, 内容
FEED = [
    ("練習-001", "みなと Web", ("1.4.0", "1.4.1"), "9.8（Critical）", "なし", "1.4.2", "なし",
     "細工した入力で、管理者でなくても設定を書き換えられる"),
    ("練習-002", "ふうりん Form", ("3.0.0", "3.0.0"), "6.5（Medium）", "あり（実際の攻撃を確認）", "3.0.1",
     "添付ファイル欄を無効にすると影響を避けられる", "添付ファイルの扱いの不備で、他人の入力内容が見える"),
    ("練習-003", "ひので Share", ("2.1.0", "2.1.2"), "8.1（High）", "なし", "2.1.3", "なし",
     "ログインした利用者が、他人のファイルを消せる"),
    ("練習-004", "くらげ DB", ("5.0", "5.99"), "7.5（High）", "なし", "なし（サポート終了のため、出ない）",
     "接続できる機器を、管理用サーバーだけに制限する", "認証なしで、一部の情報を読み出せる"),
    ("練習-005", "みなと Web", ("1.4.0", "1.4.1"), "4.3（Medium）", "なし", "1.4.2", "なし",
     "エラー画面に、内部の版の情報が出る"),
]
NOTES = {
    "1.1": ["練習-101 を修正：存在しない商品を開いたとき、エラー表示に内部のファイルの場所を出さない", "ほかの動きは変えていない"],
    "1.2": ["練習-101 の修正を含む", "在庫数の項目名を変更（データは、更新のときに自動で変換する）",
            "一覧の表示を速くした"],
}


def die(msg):
    print(msg)
    sys.exit(1)


def vt(s):
    return tuple(int(x) for x in s.split("."))


def cur_version():
    with open(CUR + "/VERSION", encoding="utf-8") as f:
        return f.read().strip()


def install(ver):
    if os.path.exists(CUR):
        shutil.rmtree(CUR)
    shutil.copytree(REL + "/" + ver, CUR)
    with open(CUR + "/VERSION", "w", encoding="utf-8") as f:
        f.write(ver + "\n")


def write_data(items):
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)


def init():
    os.makedirs(W + "/svc/data", exist_ok=True)
    install("1.0")
    write_data([{"id": 1, "name": "りんご", "stock": 12}, {"id": 2, "name": "みかん", "stock": 5},
                {"id": 3, "name": "ぶどう", "stock": 0}])
    if os.path.exists(BK):
        shutil.rmtree(BK)


def migrate_12():
    with open(DATA, encoding="utf-8") as f:
        items = json.load(f)
    for i in items:
        if "stock" in i:
            i["qty"] = i.pop("stock")
    write_data(items)


def get(path):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (PORT, path), timeout=3) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def run_checks():
    """サービスを一時的に起動して試す。戻り値：(行のリスト, NG の数, 練習-101 が未対応か)"""
    p = subprocess.Popen([sys.executable, CUR + "/app.py", str(PORT), DATA], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    rows, ng, leak = [], 0, False
    try:
        for _ in range(30):
            try:
                get("/health")
                break
            except OSError:
                time.sleep(0.2)
        else:
            return [("NG", "起動しません")], 1, False
        s, _b = get("/health")
        rows.append(("OK" if s == 200 else "NG", "応答（health）" if s == 200 else "応答（health）：結果 %d" % s))
        s, b = get("/items")
        if s == 200:
            rows.append(("OK", "商品の一覧（%d 件）" % len(b.splitlines())))
        else:
            rows.append(("NG", "商品の一覧：結果 %d（%s）" % (s, b)))
        s, b = get("/items/1")
        rows.append(("OK", "商品1件の表示") if s == 200 else ("NG", "商品1件の表示：結果 %d（%s）" % (s, b)))
        s, b = get("/items/999")
        rows.append(("OK", "存在しない商品は 404") if s == 404 else ("NG", "存在しない商品：結果 %d（404 のはず）" % s))
        leak = s == 404 and "/work" in b
    finally:
        p.terminate()
        try:
            p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill()
    ng = sum(1 for r in rows if r[0] == "NG")
    return rows, ng, leak


def check(quiet=False):
    v = cur_version()
    rows, ng, leak = run_checks()
    if quiet:
        return ng
    print("いまの版：" + v)
    for st, msg in rows:
        print("%s  %s" % (st, msg))
    print("練習-101（エラー表示に内部の場所が出る）：" + ("未対応" if leak else "対応済み"))
    if ng:
        print("動作確認の結果：NG が %d 件あります" % ng)
        sys.exit(1)
    print("動作確認の結果：すべて OK")
    return 0


def backup_ver():
    p = BK + "/app/VERSION"
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return f.read().strip()


def status():
    b = backup_ver()
    print("いまの版：" + cur_version())
    print("控え：" + ("あり（版 %s）" % b if b else "なし"))


def backup():
    b = backup_ver()
    if b and check(quiet=True):
        die("いまの状態は動作確認が NG です。この状態で控えを上書きすると、動いていた控え（版 %s）が消えます。\n"
            "先に rollback で動いていた状態へ戻してから、控えを取ってください。" % b)
    if os.path.exists(BK):
        shutil.rmtree(BK)
    os.makedirs(BK)
    shutil.copytree(CUR, BK + "/app")
    shutil.copy(DATA, BK + "/items.json")
    v = cur_version()
    print("控えを取りました（版 %s のプログラムとデータ）" % v if not b else
          "控えを取り直しました（前の控え 版 %s は上書き。今回は版 %s）" % (b, v))


def update(ver):
    if ver not in VERS[1:]:
        die("選べる版は 1.1 か 1.2 です（書き間違いです。何も変更していません）")
    if not backup_ver():
        die("先に控えを取ってください（./labctl.sh pat backup）。控えがないと、失敗したとき元に戻せません。")
    v = cur_version()
    if vt(ver) == vt(v):
        if v == "1.2" and '"stock"' in open(DATA, encoding="utf-8").read():
            die("すでに版 1.2 ですが、データがまだ変換されていません（更新の途中の状態です）。\n"
                "rollback で控えに戻してから、もう一度 update 1.2 を実行してください（何も変更していません）")
        print("すでに版 %s です（変更なし）" % v)
        return
    if vt(ver) < vt(v):
        die("いまの版（%s）より古い版です。元に戻すときは rollback を使います（何も変更していません）" % v)
    install(ver)
    msg = "版 %s → %s に更新しました。" % (v, ver)
    if ver == "1.2":
        migrate_12()
        msg += "データの形式を変換しました（stock → qty）。"
    print(msg + "次は ./labctl.sh pat check")


def rollback(mode):
    if mode not in ("all", "program"):
        die("使い方: ./labctl.sh pat rollback [all|program]（何も変更していません）")
    b = backup_ver()
    if not b:
        die("控えがありません。戻せません（更新の前に pat backup を取ります）")
    same_app = not filecmp.dircmp(CUR, BK + "/app").diff_files and not filecmp.dircmp(CUR, BK + "/app").left_only \
        and not filecmp.dircmp(CUR, BK + "/app").right_only
    same_data = filecmp.cmp(DATA, BK + "/items.json", shallow=False)
    if same_app and same_data:
        print("すでに控えと同じ状態です（変更なし）")
        return
    if same_app and mode == "program":
        print("プログラムは控えと同じですが、データは控えと違います。データも戻すには rollback を実行します（変更なし）")
        return
    v = cur_version()
    install_dir = BK + "/app"
    shutil.rmtree(CUR)
    shutil.copytree(install_dir, CUR)
    if mode == "all":
        shutil.copy(BK + "/items.json", DATA)
        if v == b:
            print("版は %s のまま、データを控えの状態に戻しました" % v)
        else:
            print("版 %s → %s に戻しました（プログラムとデータ）" % (v, b))
    else:
        print("版 %s → %s に戻しました（プログラムだけ。データは戻していません）" % (v, b))


def assets():
    for a in ASSETS:
        print("%s  %s  %s %s  %s  重要度 %s  サポート終了 %s" % a)


def feed():
    for f in FEED:
        lo, hi = f[2]
        rng = lo if lo == hi else "%s〜%s" % (lo, hi)
        print("%s  %s %s  基本点 %s" % (f[0], f[1], rng, f[3]))
        print("          悪用の確認：%s　修正版：%s" % (f[4], f[5]))
        print("          回避策：%s" % f[6])
        print("          内容：%s（架空）" % f[7])


def match():
    for f in FEED:
        lo, hi = f[2]
        hit = ["%s %s［%s・重要度%s］" % (a[0], a[1], a[4], a[5]) for a in ASSETS
               if a[2] == f[1] and vt(lo) <= vt(a[3]) <= vt(hi)]
        print("%s → %s" % (f[0], "、".join(hit) if hit else "該当なし"))


def notes():
    for v in VERS[1:]:
        print("版 %s" % v)
        for ln in NOTES[v]:
            print("  ・" + ln)


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "init":
        init()
    elif cmd == "assets":
        assets()
    elif cmd == "feed":
        feed()
    elif cmd == "match":
        match()
    elif cmd == "notes":
        notes()
    elif cmd == "check":
        check()
    elif cmd == "status":
        status()
    elif cmd == "backup":
        backup()
    elif cmd == "update":
        update(a[1] if len(a) > 1 else "")
    elif cmd == "rollback":
        rollback(a[1] if len(a) > 1 else "all")
    else:
        die("使い方: pat.py assets | feed | match | notes | check | status | backup | update 版 | rollback [all|program]")


main()
