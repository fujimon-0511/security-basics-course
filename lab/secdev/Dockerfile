# 第8回：点検の道具だけを入れた小さなイメージ（練習アプリ本体とは別）。ビルドのときだけインターネットから道具を取得する
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 HOME=/tmp
COPY secdev/requirements-tools.txt /tmp/requirements-tools.txt
RUN pip install --no-cache-dir -r /tmp/requirements-tools.txt \
 && useradd -r -u 10002 scan
# 点検する対象は、イメージの中にコピーして持つ（PC のフォルダは共有しない）
COPY secdev/sample /work/sample
COPY secdev/sbomshow.py secdev/secshow.py secdev/auditshow.py secdev/gate.sh /work/
COPY app/app.py app/tools.py app/svc.py app/evil.py /work/labapp/
COPY app/requirements.txt /work/labapp/requirements.txt
WORKDIR /work
USER scan
