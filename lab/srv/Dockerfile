# 第9回：練習用の「サーバー」の入れ物（練習アプリ本体とは別）。ビルドのときだけインターネットから OpenSSH などを取得する
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 HOME=/work/home PATH=/opt/srvlab:$PATH
RUN apt-get update \
 && apt-get install -y --no-install-recommends openssh-server openssh-client iproute2 \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /run/sshd \
 && useradd -u 10003 -d /work/home -M -s /bin/bash student \
 && usermod -p '*' student \
 && rm -f /etc/ssh/ssh_host_*
COPY srv/files/ /opt/srvlab/
RUN chmod +x /opt/srvlab/*.sh /opt/srvlab/*.py /opt/srvlab/svcctl /opt/srvlab/setconf
USER student
WORKDIR /work
CMD ["/opt/srvlab/boot.sh"]
