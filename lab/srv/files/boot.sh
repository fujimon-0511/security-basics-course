#!/bin/bash
# 練習用サーバーの起動：弱い設定を /work（メモリ上の領域）に作り、サービスを起動する
set -e
W=/work
mkdir -p $W/etc $W/run $W/app $W/home/.ssh
chmod 700 $W/home/.ssh
cp /opt/srvlab/templates/sshd_config $W/etc/sshd_config
ssh-keygen -q -t ed25519 -N "" -C "lab-hostkey" -f $W/etc/hostkey
printf 'DB_PASSWORD=FAKE-password-for-class-0000\nAPI_KEY=FAKE-key-for-class-0000\n' > $W/app/.env
printf 'name: manabi-store\nlisten: 8080\nmode: production\n' > $W/app/config.yml
chmod 644 $W/app/.env
chmod 666 $W/app/config.yml
svcctl start web
svcctl start admin
svcctl start legacy
svcctl start sshd
touch $W/run/ready
exec sleep infinity
