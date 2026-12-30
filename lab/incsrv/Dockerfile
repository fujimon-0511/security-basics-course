# 第12回：事故対応の総合演習用の入れ物（練習アプリ本体とは別）。追加の部品は入れない（Python だけ）
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH=/opt/inclab:$PATH
COPY incsrv/files/ /opt/inclab/
RUN chmod +x /opt/inclab/boot.sh /opt/inclab/inc.py
USER 10006:10006
WORKDIR /work
CMD ["/opt/inclab/boot.sh"]
