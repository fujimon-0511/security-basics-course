"""第7回：SSRF の練習用の相手先（外のネットワークへ出られない内部専用ネットワークの中だけで動く）。
環境変数 NAME が partner なら「取引先（許可した宛先）」、internal なら「社内だけの小さなサービス」として、
架空の目印の文字を返すだけ。実在のサービスや認証情報は何も扱わない。
"""
import os

from flask import Flask, Response

NAME = os.environ.get("NAME", "partner")
PORT = int(os.environ.get("PORT", "5003"))
app = Flask(__name__)

TEXT = {
    "partner": "PARTNER-CATALOG：取引先の商品カタログ（架空）。ノート／ボールペン／付せん\n",
    "internal": "INTERNAL-MARKER：社内だけの練習用メモ（架空）。外から見えてはいけない\n",
}


@app.route("/", defaults={"p": ""})
@app.route("/<path:p>")
def index(p):
    return Response(TEXT[NAME], mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
