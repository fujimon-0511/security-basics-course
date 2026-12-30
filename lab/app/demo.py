"""第3回の実験用ツール（コンテナの中だけで動く。ポートは公開しない・特権も使わない）。
使い方：python demo.py hashes | pwdemo | certinfo | wire http | wire https
パスワードを当てる道具ではありません。同じ入力が同じ値になるか・計算時間がどう違うかを見るだけです。
"""
import http.client
import socket
import sqlite3
import ssl
import sys
import threading
import time

import pwstore

DB = "/data/store.db"
HTTP_TARGET = ("127.0.0.1", 5000)
TLS_TARGET = ("tls", 5443)


def hashes():
    con = sqlite3.connect(DB)
    for name, h in con.execute("SELECT username, pw_hash FROM users ORDER BY id"):
        kind = "SHA-256（塩なし）" if pwstore.is_legacy(h) else "Argon2id（塩つき）"
        print(f"{name:6} {kind:16} 長さ{len(h):3}  {h[:44]}…")


def pwdemo():
    pw = "demo-password-0"  # この実験専用のダミー
    print(f"同じ文字列 {pw!r} を2回ハッシュします")
    a, b = pwstore.sha(pw), pwstore.sha(pw)
    print(f"  SHA-256 1回目 {a[:32]}…\n  SHA-256 2回目 {b[:32]}…  → 同じ？ {a == b}")
    c, d = pwstore.make(pw, True), pwstore.make(pw, True)
    print(f"  Argon2id 1回目 {c[:50]}…\n  Argon2id 2回目 {d[:50]}…  → 同じ？ {c == d}")
    n = 20000
    t = time.perf_counter()
    for _ in range(n):
        pwstore.sha(pw)
    t_sha = (time.perf_counter() - t) / n
    m = 5
    t = time.perf_counter()
    for _ in range(m):
        pwstore.make(pw, True)
    t_arg = (time.perf_counter() - t) / m
    print(f"1回あたりの計算時間：SHA-256 {t_sha * 1e6:.1f} マイクロ秒 ／ Argon2id {t_arg * 1000:.1f} ミリ秒")
    print(f"→ Argon2id は約 {t_arg / t_sha:,.0f} 倍かかる。ログイン1回には誤差でも、大量に試す人には大きな負担になる")


class Tap:
    """通信の途中にいる人の役。流れるバイト列をそのまま写し取って、相手に渡す"""

    def __init__(self, target):
        self.target = target
        self.seen = {"c2s": b"", "s2c": b""}
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self._run, daemon=True).start()

    def _pump(self, a, b, key):
        try:
            while True:
                d = a.recv(4096)
                if not d:
                    break
                self.seen[key] += d
                b.sendall(d)
        except OSError:
            pass
        try:
            b.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    def _run(self):
        c, _ = self.srv.accept()
        s = socket.create_connection(self.target)
        t = threading.Thread(target=self._pump, args=(s, c, "s2c"), daemon=True)
        t.start()
        self._pump(c, s, "c2s")
        t.join(3)


def show(label, data, limit=420):
    print(f"--- {label}（{len(data)} バイト）")
    if b"HTTP/1" in data[:300] or data.startswith(b"POST"):
        print(data[:limit].decode("utf-8", "replace"))
    else:
        print("先頭32バイト（16進）:", data[:32].hex(" "))
        print("文字として読める部分:", "".join(chr(x) if 32 <= x < 127 else "." for x in data[:100]))


def wire(mode):
    body = "username=alice&password=alicepass1"
    hdr = {"Content-Type": "application/x-www-form-urlencoded"}
    if mode == "http":
        tap = Tap(HTTP_TARGET)
        conn = http.client.HTTPConnection("127.0.0.1", tap.port, timeout=10)
    else:
        tap = Tap(TLS_TARGET)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE  # 自己署名なので検証を省く（この実験だけ）
        conn = http.client.HTTPSConnection("localhost", tap.port, timeout=10, context=ctx)
    conn.request("POST", "/login", body=body, headers=hdr)
    if mode == "https":
        print("使われた TLS：", conn.sock.version(), "／ 暗号スイート：", conn.sock.cipher()[0])
    r = conn.getresponse()
    r.read()
    conn.close()
    time.sleep(0.3)
    print(f"ログインの結果コード：{r.status}（302 ならログイン成功）")
    show("途中の人から見えた「送った内容」", tap.seen["c2s"])
    show("途中の人から見えた「返ってきた内容」", tap.seen["s2c"], 700)
    c2s, s2c = tap.seen["c2s"], tap.seen["s2c"]
    print("\n【まとめ】")
    print("  パスワード alicepass1 が読める？      ", "はい（丸見え）" if b"alicepass1" in c2s else "いいえ")
    print("  Cookie（session=）が読める？          ", "はい（丸見え）" if b"session=" in s2c else "いいえ")
    if mode == "https":
        print("  接続先の名前（SNI: localhost）は？    ", "見える（最初の挨拶は暗号化されていない）" if b"localhost" in c2s else "見えない")


def certinfo():
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    pem = ssl.get_server_certificate(TLS_TARGET)
    c = x509.load_pem_x509_certificate(pem.encode())
    san = c.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    print("持ち主（subject）  :", c.subject.rfc4514_string())
    print("発行者（issuer）   :", c.issuer.rfc4514_string())
    print("自己署名？         :", c.subject == c.issuer, "（持ち主と発行者が同じ）")
    print("有効期間           :", c.not_valid_before_utc.strftime("%Y-%m-%d %H:%M"), "〜", c.not_valid_after_utc.strftime("%Y-%m-%d %H:%M"), "(UTC)")
    print("対象の名前（SAN）  :", ", ".join(str(x.value) for x in san))
    print("公開鍵             :", type(c.public_key()).__name__, "（楕円曲線 P-256）")
    print("署名のアルゴリズム :", c.signature_hash_algorithm.name)
    print("指紋（SHA-256）    :", c.fingerprint(hashes.SHA256()).hex(":")[:47] + "…")
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection(TLS_TARGET, timeout=10) as s, ctx.wrap_socket(s, server_hostname="localhost"):
            print("OS の信頼リストで検証 : 成功")
    except ssl.SSLCertVerificationError as e:
        print("OS の信頼リストで検証 : 失敗 →", e.verify_message)
        print("   （信頼できる認証局が署名していないため。ブラウザの警告と同じ理由）")


def sessions():
    """第7回：サーバー側のセッションの表（FIXES=session のとき）。ID はハッシュだけ保存されている"""
    con = sqlite3.connect(DB)
    try:
        rows = con.execute("SELECT sid_hash, user_id, created, last_seen FROM sessions ORDER BY created").fetchall()
    except sqlite3.OperationalError:
        print("サーバー側のセッションの表がありません（弱い版）")
        return
    print(f"サーバー側のセッション：{len(rows)} 件")
    for h, uid, c, ls in rows[-6:]:
        print(f"  {h[:10]}…  ユーザー {uid if uid else '（ログイン前）'}  作成から {int(time.time()-c)} 秒  最後の操作から {int(time.time()-ls)} 秒")


def expire():
    """第7回：時間が過ぎたことにする（最後の操作を2時間前、作成を10時間前に書き換える）"""
    con = sqlite3.connect(DB)
    try:
        n = con.execute("UPDATE sessions SET last_seen=?, created=?", (time.time() - 7200, time.time() - 36000)).rowcount
    except sqlite3.OperationalError:
        n = 0
    con.commit()
    print(f"サーバー側のセッション {n} 件を「時間が過ぎた」状態にしました" if n else "サーバー側のセッションがありません（弱い版は、サーバーが何も覚えていないので、期限を切れない）")


def decode(val):
    """第7回：Flask の署名つき Cookie の中身（前半の JSON）を表示する。署名は検証しない（見るだけ）"""
    import base64
    import zlib
    part = val.split(".")[0]
    comp = part.startswith(".")
    raw = base64.urlsafe_b64decode(part.lstrip(".") + "=" * (-len(part) % 4))
    print(zlib.decompress(raw).decode() if comp else raw.decode())


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "hashes":
        hashes()
    elif cmd == "pwdemo":
        pwdemo()
    elif cmd == "certinfo":
        certinfo()
    elif cmd == "wire" and len(sys.argv) > 2 and sys.argv[2] in ("http", "https"):
        wire(sys.argv[2])
    elif cmd == "sessions":
        sessions()
    elif cmd == "expire":
        expire()
    elif cmd == "decode" and len(sys.argv) > 2:
        decode(sys.argv[2])
    else:
        print(__doc__)
