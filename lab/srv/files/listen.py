"""練習用の待ち受けサービス（接続すると「名前 ok」と返すだけ）。使い方: listen.py 名前 ポート 待ち受けアドレス"""
import socket
import sys

name, port, bind = sys.argv[1], int(sys.argv[2]), sys.argv[3]
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind((bind, port))
s.listen(5)
while True:
    c, _ = s.accept()
    c.sendall(f"{name} ok\n".encode())
    c.close()
