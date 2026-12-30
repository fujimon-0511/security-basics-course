# 第10回：ログと監視の練習用の入れ物（練習アプリ本体とは別）。追加の部品は入れない（Python だけ）
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PATH=/opt/monlab:$PATH
COPY monsrv/files/ /opt/monlab/
RUN chmod +x /opt/monlab/boot.sh /opt/monlab/mon.py
USER 10004:10004
WORKDIR /work
CMD ["/opt/monlab/boot.sh"]
