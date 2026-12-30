#!/bin/bash
# コンテナの中の sshd（127.0.0.1:2222）に、コンテナの中から接続して確かめる。使い方: sshtry.sh methods|authorize|login
H=/work/home/.ssh
O="-p 2222 -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=$H/known_hosts -o LogLevel=ERROR"
case ${1:-} in
  methods)    # 「何も出さずに」つないで、サーバーが受け付ける認証の方法の一覧をもらう
    ssh $O -o PreferredAuthentications=none student@127.0.0.1 2>&1 | sed 's/^student@127.0.0.1: //' ;;
  authorize)  # 公開鍵を authorized_keys に登録する（ssh-copy-id がやることと同じ）
    [ -f $H/lab_key.pub ] || { echo "先に ssh-keygen で鍵を作ってください（$H/lab_key.pub がありません）"; exit 1; }
    if grep -qxF "$(cat $H/lab_key.pub)" $H/authorized_keys 2>/dev/null; then msg="この鍵はすでに登録済みです（足していません）"
    else cat $H/lab_key.pub >> $H/authorized_keys; msg="登録しました"; fi
    chmod 600 $H/authorized_keys
    echo "$msg。authorized_keys の行数：$(wc -l < $H/authorized_keys)（権限 $(stat -c %a $H/authorized_keys)）" ;;
  login)
    ssh $O -i $H/lab_key -o IdentitiesOnly=yes student@127.0.0.1 'echo "ログイン成功：ユーザー $(id -un)"' 2>&1 ;;
  *) echo "使い方: sshtry.sh methods|authorize|login" ;;
esac
