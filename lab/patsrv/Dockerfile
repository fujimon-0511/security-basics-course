# 第11回：パッチ適用の練習用の入れ物（練習アプリ本体とは別）。追加の部品は入れない（Python だけ）
# 中身の「古い版／新しい版」は、この講座が書いた無害な小さなプログラム（本物の弱点のあるソフトは入っていない）
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH=/opt/patlab:$PATH
COPY patsrv/files/ /opt/patlab/
RUN chmod +x /opt/patlab/boot.sh /opt/patlab/pat.py
USER 10005:10005
WORKDIR /work
CMD ["/opt/patlab/boot.sh"]
