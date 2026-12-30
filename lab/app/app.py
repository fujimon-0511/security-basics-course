"""まなびストア：情報セキュリティ講座用の練習アプリ（架空の通販サイト）。
教材用に、わざと弱点を入れてあります。必ず自分のPCの中だけで動かしてください。

弱点の入れ方：各所で fixed("名前") を使い、環境変数 FIXES に名前が入っていれば「直した版」で動く。
  例）FIXES=sqli,xss  /  FIXES=all で全部直す。
  弱点の一覧は lab/README.md を参照。回が進んだら、ここに弱点（と fixed の分岐）を足していく。
"""
import hmac
import os
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request

from flask import (Flask, Response, abort, g, redirect, render_template,
                   request, send_from_directory, session, url_for)
from markupsafe import Markup

import pwstore

DB_PATH = os.environ.get("DB_PATH", "/data/store.db")
FIXES = {x.strip() for x in os.environ.get("FIXES", "").split(",") if x.strip()}

TLS_MODE = os.environ.get("TLS") == "1"  # 1 なら HTTPS 用のサーバーとして動く（第3回）

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dummy-secret-for-lab-only")


def fixed(name):
    """この弱点を直した版で動かすか"""
    return "all" in FIXES or name in FIXES


# 弱点（第3回）：Cookie の属性（HttpOnly・SameSite・Secure）を付けない。FIXES=cookie で付ける
# Secure は HTTPS のサーバー（TLS=1）だけに付ける（HTTP の 8871 で付けるとログインできなくなるため）
app.config.update(
    SESSION_COOKIE_HTTPONLY=fixed("cookie"),
    SESSION_COOKIE_SAMESITE="Lax" if fixed("cookie") else None,
    SESSION_COOKIE_SECURE=bool(fixed("cookie") and TLS_MODE),
)


# ---------- データベース ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d:
        d.close()


def make_hash(pw):
    # 弱点（第3回）：既定は塩なしの SHA-256。FIXES=pwhash で、塩つきの Argon2id（遅いハッシュ）にする
    return pwstore.make(pw, slow=fixed("pwhash"))


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE,
        email TEXT, pw_hash TEXT, role TEXT);
    CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT, price INTEGER, description TEXT);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, product_id INTEGER,
        qty INTEGER, unit_price INTEGER, created_at TEXT);
    CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, product_id INTEGER, author TEXT, body TEXT);
    """)
    if fixed("session"):  # 第7回：サーバー側のセッションの表（直した版のときだけ作る。第1回の表の一覧を変えないため）
        con.execute("CREATE TABLE IF NOT EXISTS sessions(sid_hash TEXT PRIMARY KEY, user_id INTEGER, created REAL, last_seen REAL)")
    if "display_name" not in [r[1] for r in con.execute("PRAGMA table_info(users)")]:
        con.execute("ALTER TABLE users ADD COLUMN display_name TEXT")  # 第7回：表示名（CSRF の練習で書き換える）
    if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        # 以下はすべて架空のデータ（パスワードは練習用のダミー）
        con.executemany("INSERT INTO users(username,email,pw_hash,role) VALUES(?,?,?,?)", [
            ("alice", "alice@example.com", make_hash("alicepass1"), "user"),
            ("bob", "bob@example.com", make_hash("bobpass2"), "user"),
            ("admin", "admin@example.com", make_hash("adminpass3"), "admin"),
        ])
        con.executemany("INSERT INTO products(name,price,description) VALUES(?,?,?)", [
            ("ノート A5（5冊）", 600, "方眼の学習用ノート。"),
            ("ボールペン 黒", 150, "なめらかに書ける 0.5mm。"),
            ("付せんセット", 300, "5色・各50枚。"),
            ("マウスパッド", 1200, "手首にやさしい厚め生地。"),
            ("USBメモリ 32GB", 1500, "データ持ち運び用。"),
            ("デスクライト", 3800, "目にやさしい LED。"),
        ])
        con.executemany("INSERT INTO orders(user_id,product_id,qty,unit_price,created_at) VALUES(?,?,?,?,?)", [
            (1, 1, 2, 600, "2026-01-10 10:00"), (1, 5, 1, 1500, "2026-01-15 21:30"),
            (2, 6, 1, 3800, "2026-01-12 09:15"), (2, 2, 3, 150, "2026-01-20 18:45"),
        ])
        con.executemany("INSERT INTO reviews(product_id,author,body) VALUES(?,?,?)", [
            (1, "alice", "書きやすくて続けやすいです。"), (6, "bob", "夜の勉強に助かっています。"),
        ])
        con.commit()
    con.close()


# ---------- ログイン状態 ----------
# 第7回：既定（弱い版）は、Flask の署名つき Cookie に uid を入れる方式（第3回の説明どおり）。
# FIXES=session で、「ランダムな ID ＋ サーバー側の表」方式に切り替える（ログイン時に ID を作り直す・
# ログアウトでサーバー側から消す・使わないと期限切れ・作ってから一定時間で期限切れ）
SESSION_IDLE = int(os.environ.get("SESSION_IDLE", "1800"))   # 何も操作しない時間の上限（秒）
SESSION_ABS = int(os.environ.get("SESSION_ABS", "28800"))    # 作ってからの上限（秒）


def _h(sid):
    import hashlib
    return hashlib.sha256(sid.encode()).hexdigest()  # ID そのものでなくハッシュを保存（DB が漏れても使えない）


def new_session(uid):
    """新しい ID を作る。古い ID はサーバー側から消す（ログイン時の作り直し）"""
    old = session.get("sid")
    if old:
        db().execute("DELETE FROM sessions WHERE sid_hash=?", (_h(old),))
    session.clear()
    sid = secrets.token_urlsafe(32)
    now = time.time()
    db().execute("INSERT INTO sessions(sid_hash,user_id,created,last_seen) VALUES(?,?,?,?)", (_h(sid), uid, now, now))
    db().commit()
    session["sid"] = sid


def login_user(uid):
    if fixed("session"):
        new_session(uid)
    else:
        session["uid"] = uid  # 弱い版：ID そのものを Cookie に入れ、サーバーは何も覚えない


def logout_user():
    if fixed("session") and session.get("sid"):
        db().execute("DELETE FROM sessions WHERE sid_hash=?", (_h(session["sid"]),))
        db().commit()
    session.clear()


def current_user():
    if "user" in g:
        return g.user
    g.user = None
    if fixed("session"):
        sid = session.get("sid")
        row = db().execute("SELECT * FROM sessions WHERE sid_hash=?", (_h(sid),)).fetchone() if sid else None
        if row and row["user_id"]:
            now = time.time()
            if now - row["last_seen"] > SESSION_IDLE or now - row["created"] > SESSION_ABS:
                db().execute("DELETE FROM sessions WHERE sid_hash=?", (row["sid_hash"],))  # 期限切れ
                db().commit()
            else:
                db().execute("UPDATE sessions SET last_seen=? WHERE sid_hash=?", (now, row["sid_hash"]))
                db().commit()
                g.user = db().execute("SELECT * FROM users WHERE id=?", (row["user_id"],)).fetchone()
        return g.user
    uid = session.get("uid")
    if uid:
        g.user = db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return g.user


# ---------- 第7回：CSRF 対策（FIXES=csrf） ----------
ALLOWED_ORIGINS = {"http://127.0.0.1:8871", "http://localhost:8871",
                   "https://127.0.0.1:8872", "https://localhost:8872"}  # このサイト自身の入り口（許可リスト）


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def csrf_guard():
    if not fixed("csrf") or request.method in ("GET", "HEAD", "OPTIONS") or request.endpoint == "login":
        return None
    origin = request.headers.get("Origin")  # ブラウザが付ける「どこのページから送ったか」
    if origin is not None and origin not in ALLOWED_ORIGINS:
        return Response("403 拒否：Origin が許可リストにありません（別オリジンのページから送られた）", 403, mimetype="text/plain")
    sent = request.form.get("csrf_token", "")
    real = session.get("csrf", "")
    if not real or not hmac.compare_digest(sent.encode(), real.encode()):
        return Response("403 拒否：CSRF トークンが違います（フォームから送られていない）", 403, mimetype="text/plain")
    return None


@app.context_processor
def inject():
    def csrf_field():  # フォームに入れる隠しトークン。弱い版では何も出さない
        return Markup(f'<input type="hidden" name="csrf_token" value="{csrf_token()}">') if fixed("csrf") else ""
    return {"me": current_user(), "csrf_field": csrf_field}


# ---------- 画面 ----------
@app.route("/")
def index():
    rows = db().execute("SELECT * FROM products ORDER BY id").fetchall()
    return render_template("index.html", products=rows)


@app.route("/search")
def search():
    q = request.args.get("q", "")
    if fixed("sqli"):
        rows = db().execute("SELECT * FROM products WHERE name LIKE ?", (f"%{q}%",)).fetchall()
    else:
        # 弱点（第6回）：入力を SQL の文字列にそのまま連結している
        rows = db().execute(f"SELECT * FROM products WHERE name LIKE '%{q}%'").fetchall()
    # 弱点（第6回）：検索語をエスケープせずに表示する（|safe）。直した版は Jinja の自動エスケープに任せる
    shown = q if fixed("xss") else Markup(q)
    return render_template("search.html", q=shown, products=rows)


@app.route("/login", methods=["GET", "POST"])
def login():
    err = None
    if request.method == "POST":
        pw = request.form.get("password", "")
        u = db().execute("SELECT * FROM users WHERE username=?", (request.form.get("username", ""),)).fetchone()
        ok = pwstore.verify(u["pw_hash"] if u else None, pw, slow=fixed("pwhash"))
        if u and ok:
            if fixed("pwhash") and pwstore.is_legacy(u["pw_hash"]):
                # 古い形式（塩なし SHA-256）の人は、ログインできたときに新しい形式へ置き換える
                db().execute("UPDATE users SET pw_hash=? WHERE id=?", (pwstore.make(pw, slow=True), u["id"]))
                db().commit()
            login_user(u["id"])
            return redirect(url_for("index"))
        err = "ユーザー名かパスワードが違います"
    if fixed("session") and not current_user() and not session.get("sid"):
        # ログイン前の「仮の ID」を作る（ログイン時に作り直すことを確かめるため）
        sid = secrets.token_urlsafe(32)
        db().execute("INSERT INTO sessions(sid_hash,user_id,created,last_seen) VALUES(?,?,?,?)",
                     (_h(sid), None, time.time(), time.time()))
        db().commit()
        session["sid"] = sid
    return render_template("login.html", err=err)


@app.route("/logout")  # 簡略化のため GET。実際は POST＋トークンにする（第7回の補足）
def logout():
    logout_user()
    return redirect(url_for("index"))


@app.route("/product/<int:pid>")
def product(pid):
    p = db().execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    rv = db().execute("SELECT * FROM reviews WHERE product_id=? ORDER BY id", (pid,)).fetchall()
    return render_template("product.html", p=p, reviews=rv, safe_reviews=not fixed("xss"))


@app.route("/product/<int:pid>/review", methods=["POST"])
def review(pid):
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    db().execute("INSERT INTO reviews(product_id,author,body) VALUES(?,?,?)",
                 (pid, u["username"], request.form.get("body", "")))
    db().commit()
    return redirect(url_for("product", pid=pid))


@app.route("/order", methods=["POST"])
def order():
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    pid = int(request.form.get("product_id", 0))
    qty = max(1, int(request.form.get("qty", 1)))
    p = db().execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    if fixed("price"):
        unit = p["price"]
    else:
        # 弱点（第4・7回）：画面から送られてきた価格をそのまま信用している
        unit = int(request.form.get("price", p["price"]))
    db().execute("INSERT INTO orders(user_id,product_id,qty,unit_price,created_at) VALUES(?,?,?,?,datetime('now','localtime'))",
                 (u["id"], pid, qty, unit))
    db().commit()
    return redirect(url_for("orders"))


@app.route("/orders")
def orders():
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    uid = u["id"]
    if not fixed("idor"):
        # 弱点（第7回）：URL の user_id を信じ、本人かどうか確かめない
        uid = int(request.args.get("user_id", uid))
    rows = db().execute(
        "SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id WHERE o.user_id=? ORDER BY o.id", (uid,)).fetchall()
    return render_template("orders.html", orders=rows, uid=uid)


@app.route("/order/<int:oid>")
def order_detail(oid):
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    o = db().execute("SELECT o.*, p.name FROM orders o JOIN products p ON p.id=o.product_id WHERE o.id=?", (oid,)).fetchone()
    if not o:
        abort(404)
    if fixed("idor") and o["user_id"] != u["id"] and u["role"] != "admin":
        # 直した版：注文の持ち主（か管理者）でなければ拒否する
        abort(403)
    # 弱点（第7回）：ログインしていれば、他人の注文番号でも見られる
    return render_template("order_detail.html", o=o)


@app.route("/profile", methods=["GET", "POST"])
def profile():
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    if request.method == "POST":
        # 状態を変える操作。弱い版は「ログイン中の Cookie が付いていれば本人の操作」とみなす（第7回：CSRF）
        name = request.form.get("display_name", "")[:20]
        db().execute("UPDATE users SET display_name=? WHERE id=?", (name, u["id"]))
        db().commit()
        return redirect(url_for("profile"))
    return render_template("profile.html")


@app.route("/admin")
def admin():
    u = current_user()
    if fixed("admin"):
        # 直した版：ログインしていなければログイン画面へ（認証）、管理者でなければ 403（認可）。弱点版は誰でも見られる
        if not u:
            return redirect(url_for("login"))
        if u["role"] != "admin":
            abort(403)
    users = db().execute("SELECT id,username,email,role FROM users").fetchall()
    allorders = db().execute(
        "SELECT o.*, p.name, u.username FROM orders o JOIN products p ON p.id=o.product_id "
        "JOIN users u ON u.id=o.user_id ORDER BY o.id").fetchall()
    return render_template("admin.html", users=users, orders=allorders)


# ---------- 第6回：コマンドインジェクションとパストラバーサル ----------
DOCS_DIR = "/app/docs"  # 利用ガイドを置いたフォルダ。この外のファイルは見せてはいけない


@app.after_request
def add_csp(resp):
    # 補助の層（第6回）：FIXES=csp で、ブラウザに「自分のサイト以外のスクリプトは動かさない」と伝える
    if fixed("csp"):
        resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'"
    return resp


@app.route("/tools/count")
def tools_count():
    # 商品名カタログに語が何行あるか数える。数える処理は、外のネットワークへ出られない別コンテナ（tools）がやる
    word = request.args.get("word", "")
    url = "http://tools:5001/count?" + urllib.parse.urlencode({"word": word})
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            out, code = r.read().decode(), 200
    except urllib.error.HTTPError as e:
        out, code = e.read().decode(), e.code
    except OSError:
        out, code = "ツール用コンテナに接続できません", 502
    return Response(out, status=code, mimetype="text/plain")


@app.route("/guide")
def guide():
    name = request.args.get("name", "shipping.txt")
    if fixed("path"):
        # 直した版：最終的な場所を求めて、決められたフォルダの中かを確かめる
        base = os.path.realpath(DOCS_DIR)
        try:
            target = os.path.realpath(os.path.join(base, name))
        except ValueError:  # NUL 文字などパスに使えない入力は「見つからない」として扱う
            abort(404)
        if os.path.commonpath([base, target]) != base:
            abort(404)
    else:
        # 弱点（第6回）：入力を、確かめずにパスにつなげて開く
        target = os.path.join(DOCS_DIR, name)
    try:
        with open(target, encoding="utf-8") as f:
            text = f.read()
    except (OSError, ValueError):
        abort(404)
    return Response(text, mimetype="text/plain")


# ---------- 第7回：SSRF（URL を渡すとサーバーが代わりに取りに行く機能） ----------
ALLOWED_FETCH = {("http", "partner", 5003)}  # 許可した宛先（取引先の練習用サービス）だけ


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # 転送（リダイレクト）先へは行かない


@app.route("/preview")
def preview():
    if not current_user():
        return redirect(url_for("login"))
    url = request.args.get("url", "")
    try:
        p = urllib.parse.urlsplit(url)
        if p.scheme not in ("http", "https"):
            return Response("400 http か https の URL だけです", 400, mimetype="text/plain")
        if fixed("ssrf"):
            # 直した版：scheme・ホスト名・ポートが許可した組と完全に一致するときだけ。ユーザー名つき URL は断る
            if (p.scheme, p.hostname, p.port) not in ALLOWED_FETCH or p.username or p.password:
                return Response("403 許可していない宛先です", 403, mimetype="text/plain")
            opener = urllib.request.build_opener(_NoRedirect)
        else:
            # 弱点（第7回）：どこへでもサーバーが取りに行く
            opener = urllib.request.build_opener()
        with opener.open(url, timeout=5) as r:
            body = r.read(1000).decode("utf-8", "replace")
    except (OSError, ValueError):
        return Response("502 取得できませんでした", 502, mimetype="text/plain")
    return Response(body, mimetype="text/plain")


# ---------- 第7回：ファイルアップロード ----------
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "/data/uploads")
UPLOAD_MAX = 100 * 1024  # 直した版の上限（100 KiB）
UPLOAD_TYPES = {".txt": "text/plain", ".png": "image/png"}
if fixed("upload"):
    app.config["MAX_CONTENT_LENGTH"] = UPLOAD_MAX + 4096  # 大きすぎる送信は読み込む前に 413


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if not current_user():
        return redirect(url_for("login"))
    if request.method == "GET":
        return render_template("upload.html")
    f = request.files.get("file")
    if not f or not f.filename:
        return Response("400 ファイルがありません", 400, mimetype="text/plain")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    if fixed("upload"):
        # 直した版：①種類の許可リスト ②大きさ ③中身の確認 ④保存名はサーバーが決める
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in UPLOAD_TYPES:
            return Response("400 許可していない種類です（txt と png だけ）", 400, mimetype="text/plain")
        data = f.read(UPLOAD_MAX + 1)
        if len(data) > UPLOAD_MAX:
            return Response("413 大きすぎます（100 KiB まで）", 413, mimetype="text/plain")
        if ext == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return Response("400 中身が png ではありません", 400, mimetype="text/plain")
        if ext == ".txt":
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                return Response("400 中身が文字ファイルではありません", 400, mimetype="text/plain")
        name = secrets.token_hex(8) + ext
    else:
        # 弱点（第7回）：送られた名前のまま・種類も大きさも確かめずに保存する
        name = os.path.basename(f.filename)
        data = f.read()
    with open(os.path.join(UPLOAD_DIR, name), "wb") as out:
        out.write(data)
    return Response(f"保存しました：/uploads/{name}（{len(data)} バイト）\n", mimetype="text/plain")


@app.route("/uploads/<path:name>")
def uploaded(name):
    if fixed("upload"):
        import re
        ext = os.path.splitext(name)[1].lower()
        if not re.fullmatch(r"[0-9a-f]{16}\.(txt|png)", name):
            abort(404)
        resp = send_from_directory(UPLOAD_DIR, name, mimetype=UPLOAD_TYPES[ext])  # 種類は保存名の拡張子から、こちらで決める
        resp.headers["X-Content-Type-Options"] = "nosniff"  # ブラウザの中身の推測をやめさせる
        return resp
    return send_from_directory(UPLOAD_DIR, name)  # 弱い版：拡張子から種類を決めて、そのまま返す


@app.route("/healthz")
def healthz():
    return "ok"


if not os.environ.get("SKIP_INIT"):  # HTTPS 側のコンテナは、HTTP 側が作ったデータを使う
    init_db()
if __name__ == "__main__":
    # コンテナの中。外には compose が 127.0.0.1 だけ公開する
    if TLS_MODE:
        import tlsutil
        app.run(host="0.0.0.0", port=5443, ssl_context=tlsutil.make_context())
    else:
        app.run(host="0.0.0.0", port=5000)
