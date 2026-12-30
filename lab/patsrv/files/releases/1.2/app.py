# 練習用の小さな在庫サービス（版 1.2）。使い方: python3 app.py ポート データファイル
# この版は、データの項目名を変える新機能つき（更新のときに pat.py がデータを変換する）。わざと動作に不具合がある練習用の版
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

VERSION = "1.2"
DATA = sys.argv[2]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, text):
        b = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        try:
            items = json.load(open(DATA, encoding="utf-8"))
            if self.path == "/health":
                self.send(200, "ok version=" + VERSION)
            elif self.path == "/items":
                self.send(200, "\n".join("%d %s %d" % (i["id"], i["name"], i["quantity"]) for i in items))
            elif re.fullmatch(r"/items/\d+", self.path):
                n = int(self.path.split("/")[2])
                for i in items:
                    if i["id"] == n:
                        return self.send(200, "%d %s %d" % (i["id"], i["name"], i["quantity"]))
                self.send(404, "見つかりません（商品番号 %d）" % n)
            else:
                self.send(404, "ページがありません")
        except Exception:
            self.send(500, "サーバーのエラー")


HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
