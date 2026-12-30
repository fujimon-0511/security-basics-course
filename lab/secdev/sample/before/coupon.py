"""まなびストア：クーポン機能（開発中の「弱い版」）。
点検の練習用です。動かさず、読んで・道具で点検するだけです（データはすべて架空）。"""
import hashlib
import random
import sqlite3
import subprocess

from flask import Flask, abort, request, session

app = Flask(__name__)
COUPON_SECRET = "FAKE-SECRET-for-class-0000"  # クーポンの署名に使う鍵
DB_PATH = "/data/store.db"


def db():
    return sqlite3.connect(DB_PATH)


def new_code():
    # クーポンコードを作る（8文字）
    return "".join(random.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))


def sign(code):
    # コードの署名（偽造されていないかの確認用）
    return hashlib.md5((COUPON_SECRET + code).encode()).hexdigest()


def pick_banner():
    # トップ画面の見出しを1つ選ぶ（見た目だけ）
    return random.choice(["春のセール", "新生活応援", "送料無料"])


@app.route("/coupon/<int:cid>")
def show_coupon(cid):
    if not session.get("uid"):
        abort(401)
    row = db().execute("SELECT code, percent FROM coupons WHERE id=?", (cid,)).fetchone()
    if row is None:
        abort(404)
    return {"code": row[0], "percent": row[1]}


@app.route("/coupon/search")
def search_coupon():
    word = request.args.get("q", "")
    rows = db().execute(f"SELECT code FROM coupons WHERE note LIKE '%{word}%'").fetchall()
    return {"codes": [r[0] for r in rows]}


@app.route("/coupon/export")
def export_coupon():
    name = request.args.get("name", "all")
    subprocess.run(f"sqlite3 {DB_PATH} 'SELECT code FROM coupons' > /tmp/{name}.csv", shell=True)
    return {"saved": f"/tmp/{name}.csv"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
