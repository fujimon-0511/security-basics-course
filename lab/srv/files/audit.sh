#!/bin/bash
# 練習用サーバーの点検。使い方: audit.sh list|ports|files|ssh|all
say(){ if [ "$1" = OK ]; then echo "OK  $2"; else echo "NG  $2"; fi; }
list(){ echo "待ち受け中のポート（アドレス:ポート）："; ss -tlnH | awk '{print "  " $4}' | sort -t: -k2 -n; }
ports(){
  echo "--- ポート"
  ss -tlnH | awk '{print $4}' > /tmp/listen.txt
  grep -q ':2121$' /tmp/listen.txt && say NG "2121番が待ち受け中（使っていないサービス）" || say OK "2121番は閉じている"
  if grep -q ':9000$' /tmp/listen.txt; then
    grep -q '^127.0.0.1:9000$' /tmp/listen.txt && say OK "9000番（管理画面）は 127.0.0.1 だけ" || say NG "9000番（管理画面）が 127.0.0.1 以外でも待ち受け中（$(grep ':9000$' /tmp/listen.txt | head -1)）"
  else say OK "9000番は閉じている"; fi
  if grep -q '^0.0.0.0:8080$' /tmp/listen.txt; then say OK "8080番（公開サイト）は全部のアドレスで動いている"
  elif grep -q ':8080$' /tmp/listen.txt; then say NG "8080番（公開サイト）が $(grep ':8080$' /tmp/listen.txt | head -1) だけ（公開できない）"
  else say NG "8080番（公開サイト）が止まっている（止めすぎ）"; fi
}
files(){
  echo "--- ファイルの権限"
  p=$(stat -c %a /work/app/.env); [ "${p:1:2}" = 00 ] && say OK ".env は持ち主だけ（$p）" || say NG ".env を持ち主以外も読める（$p）"
  p=$(stat -c %a /work/app/config.yml); [ "$(( 8#$p & 8#022 ))" = 0 ] && say OK "config.yml は持ち主以外が書き換えられない（$p）" || say NG "config.yml を持ち主以外も書き換えられる（$p）"
}
ssh_(){
  echo "--- SSH の設定（sshd -T の実効値。設定ファイルを読んだ結果）"
  t=$(/usr/sbin/sshd -T -f /work/etc/sshd_config 2>&1) || { echo "設定にエラーがあります：$t"; return; }
  for k in permitrootlogin passwordauthentication kbdinteractiveauthentication permitemptypasswords x11forwarding; do
    v=$(echo "$t" | awk -v k=$k '$1==k{print $2}')
    [ "$v" = no ] && say OK "$k = $v" || say NG "$k = $v"
  done
  echo "--- 動いている sshd の実際の動き（再起動を忘れると、設定ファイルと食い違う）"
  m=$(sshtry.sh methods | grep -o '([^)]*)' | head -1 | tr -d '()')
  if [ -z "$m" ]; then say NG "動いている sshd に接続できない（止まっている？）"
  elif echo "$m" | grep -qE 'password|keyboard-interactive'; then say NG "受け付ける認証の方法：$m（パスワード系が残っている）"
  else say OK "受け付ける認証の方法：$m"; fi
  if [ -f /work/home/.ssh/lab_key ]; then
    sshtry.sh login | grep -q 'ログイン成功' && say OK "鍵でのログイン：成功" || say NG "鍵でのログイン：失敗（締め出されていないか確認）"
  else echo "--  鍵はまだない（ログインの確認は、鍵を作ったあと）"; fi
}
case ${1:-all} in
  list) list ;; ports) ports ;; files) files ;; ssh) ssh_ ;;
  all) ports; files; ssh_ ;;
  *) echo "使い方: audit.sh list|ports|files|ssh|all" ;;
esac
