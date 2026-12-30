"""まなびストア：クーポン機能（直した版）。
点検の練習用です。動かさず、読んで・道具で点検するだけです（データはすべて架空）。"""
import csv
import hashlib
import hmac
import io
import os
import random
import secrets
import sqlite3

from flask import Flask, Response, abort, request, session

app = Flask(__name__)
COUPON_KEY = os.environ["COUPON_KEY"]  # 鍵はコードに書かない。環境変数に無ければ起動しない
DB_PATH = "/data/store.db"


def db():
    return sqlite3.connect(DB_PATH)


def new_code():
    # 推測されにくい乱数（secrets）でコードを作る。
    # 下の文字の並びは秘密ではない（誤検知）ので、理由をつけて検査から外す（pragma の行）
    return "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))  # pragma: allowlist secret


def sign(code):
    # 鍵つきのハッシュ（HMAC-SHA-256）で署名する
    return hmac.new(COUPON_KEY.encode(), code.encode(), hashlib.sha256).hexdigest()


def pick_banner():
    # トップ画面の見出しを1つ選ぶ。見た目だけで安全には関係しないので、理由をつけて検査から外す（nosec の行）
    return random.choice(["春のセール", "新生活応援", "送料無料"])  # nosec B311


@app.route("/coupon/<int:cid>")
def show_coupon(cid):
    uid = session.get("uid")
    if not uid:
        abort(401)
    # 持ち主（owner）が自分のものだけ取り出す。他人のものは「無い」と同じ扱い
    row = db().execute("SELECT code, percent FROM coupons WHERE id=? AND owner=?", (cid, uid)).fetchone()
    if row is None:
        abort(404)
    return {"code": row[0], "percent": row[1]}


@app.route("/coupon/search")
def search_coupon():
    word = request.args.get("q", "")
    rows = db().execute("SELECT code FROM coupons WHERE note LIKE ?", (f"%{word}%",)).fetchall()
    return {"codes": [r[0] for r in rows]}


@app.route("/coupon/export")
def export_coupon():
    # 外部コマンドを使わず、Python の中で CSV を作って返す
    buf = io.StringIO()
    csv.writer(buf).writerows(db().execute("SELECT code FROM coupons").fetchall())
    return Response(buf.getvalue(), mimetype="text/csv")


if __name__ == "__main__":
    # コンテナの中なので、全部のアドレスで待つ。外への公開は compose で 127.0.0.1 だけに絞る（nosec の行）
    app.run(host="0.0.0.0", port=5000)  # nosec B104
