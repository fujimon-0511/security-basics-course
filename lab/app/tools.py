"""第6回：語の数を数える小さな内部サービス（外のネットワークへ出られない別コンテナで動く）。
弱点（コマンドインジェクション）の入り口。FIXES=cmdi で直した版になる。
"""
import os
import re
import subprocess

from flask import Flask, Response, request

FIXES = {x.strip() for x in os.environ.get("FIXES", "").split(",") if x.strip()}
CATALOG = "/app/catalog.txt"
app = Flask(__name__)


def fixed(name):
    return "all" in FIXES or name in FIXES


@app.route("/count")
def count():
    word = request.args.get("word", "")
    if fixed("cmdi"):
        # 直した版：①許可リスト（英数字・かな・漢字だけ、20文字まで）で確かめる
        if not re.fullmatch(r"[0-9A-Za-zぁ-んァ-ヶー一-龠]{1,20}", word):
            return Response("使えない文字があります（英数字・かな・漢字の20文字まで）", status=400, mimetype="text/plain")
        # ②シェルを通さず、引数を別々に渡す（"--" は「ここから先は語」の印）
        r = subprocess.run(["grep", "-c", "--", word, CATALOG], capture_output=True, text=True, timeout=5)
        out = r.stdout
    else:
        # 弱点（第6回）：入力を文字列に連結して、シェルに実行させている
        out = os.popen(f"grep -c {word} {CATALOG}").read()
    return Response(out, mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
