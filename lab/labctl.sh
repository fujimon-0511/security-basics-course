#!/bin/bash
# 練習アプリ「まなびストア」の操作スクリプト ※WSL の Ubuntu で実行する
#   ./labctl.sh start    作って起動（初回は数分）。http://localhost:8871 で開く（HTTPS は https://localhost:8872）
#   ./labctl.sh stop     停止（データは残る）
#   ./labctl.sh reset    データも含めて初期状態に作り直す
#   ./labctl.sh shell    アプリのコンテナの中に入る
#   ./labctl.sh check    動作確認（画面・ログイン・HTTPS を確かめる）
#   ./labctl.sh logs     ログを見る
#   ./labctl.sh tables   DB の表の名前とユーザー数を表示
#   ./labctl.sh tryfail [回数]  alice に間違ったパスワードを送る（既定5回・最大6回）。第2回用
#   ./labctl.sh loginlog ログインの記録の直近6件を、時刻と結果コードで表示。第2回用
#   ./labctl.sh hashes   DB に保存されたパスワードの形を表示。第3回用
#   ./labctl.sh pwdemo   同じ文字列を2回ハッシュ／計算時間の比較（SHA-256 と Argon2id）。第3回用
#   ./labctl.sh wire http|https  通信の途中の人から何が見えるか（コンテナの中だけで実験）。第3回用
#   ./labctl.sh certinfo HTTPS サーバーの証明書の中身を表示。第3回用
#   ./labctl.sh cookie   ログインで返る Set-Cookie の属性を HTTP と HTTPS で見比べる。第3回用
#   ./labctl.sh authz    未ログイン・alice・admin で画面を開き、認証と認可の結果を並べる。第3回用
#   ./labctl.sh mode | search 語 | reflect 語 | review 本文 | reviews | count 語 | guide 名前 | isolated   第6回用（手順書のとおりに使う）
#   ./labctl.sh idor | profile | csrf attack|notoken|noorigin|badtoken|normal | session cookie|replay|fixation|expire|list | ssrf URL | upload text|html|big|png|fakepng [bob]   第7回用
#   ./labctl.sh dev build | show|diff | bandit|secrets|sbom|audit|gate before|after   第8回用（点検の道具。dyn は余裕があれば）
#   ./labctl.sh srv build|start|stop|reset|ports|audit|svc|exec|ssh|fw|cloud   第9回用（練習用サーバー。手順書のとおりに使う）
#   ./labctl.sh mon build|start|stop|reset|traffic|applog|show|merge|conf|set|demo|scan|detect|chain   第10回用（ログと監視の練習用。手順書のとおりに使う）
#   ./labctl.sh pat build|start|stop|reset|assets|feed|match|notes|check|status|backup|update|rollback   第11回用（パッチ適用の練習用。手順書のとおりに使う）
#   ./labctl.sh inc build|start|stop|reset|who|trace|evidence|verify|contain|fixcheck|recover|report   第12回用（事故対応の総合演習。手順書のとおりに使う）
#   FIXES=sqli,xss ./labctl.sh start  直した版で起動（第3回以降。名前は lab/README.md の表）
set -e
cd "$(dirname "$0")"
URL=http://127.0.0.1:8871
TLSURL=https://127.0.0.1:8872
wait_up(){ for _ in $(seq 1 40); do curl -sf $URL/healthz >/dev/null 2>&1 && curl -skf $TLSURL/healthz >/dev/null 2>&1 && return 0; sleep 1; done; echo "起動に失敗しました。./labctl.sh logs を見てください"; return 1; }
# --- 第7回用の道具 ---
code(){ curl -s -o /dev/null -w '%{http_code}' "$@"; }
login(){ curl -s -c "$3" -b "$3" -o /dev/null -d "username=$1&password=$2" $URL/login || true; }   # 使い方: login 名前 パスワード jarファイル
token(){ curl -s -b "$1" -c "$1" $URL/profile | grep -o 'name="csrf_token" value="[^"]*"' | sed 's/.*value="//; s/"$//' || true; }
dispname(){ curl -s -b "$1" $URL/profile | grep -o '<b id="dn">[^<]*</b>' | sed 's/<[^>]*>//g' || true; }
sesval(){ awk -F'\t' '$6=="session"{print $7}' "$1"; }
dexec(){ docker compose exec -T web python demo.py "$@"; }
case "${1:-}" in
  start) docker compose up -d --build && wait_up && echo "起動しました：http://localhost:8871 （HTTPS：https://localhost:8872）" ;;
  stop)  docker compose stop ;;
  reset) docker compose down -v && docker compose up -d --build && wait_up && echo "初期状態で起動しました：http://localhost:8871 （HTTPS：https://localhost:8872）" ;;
  shell) docker compose exec web bash ;;
  logs)  docker compose logs --tail 50 web ;;
  tables) docker compose exec web python -c "import sqlite3;c=sqlite3.connect('/data/store.db');print([r[0] for r in c.execute(\"select name from sqlite_master where type='table'\")]);print(c.execute('select count(*) from users').fetchone()[0])" ;;
  tryfail)
    n=${2:-5}; [ "$n" -gt 6 ] && { echo "最大6回までです。6回にします"; n=6; }
    for i in $(seq 1 $n); do
      curl -s -o /dev/null -w "間違い $i 回目：結果 %{http_code}、%{time_total} 秒\n" -d "username=alice&password=wrong$i" $URL/login
    done
    curl -s -o /dev/null -w "正しいパスワード：結果 %{http_code}（302 ならログイン成功）\n" -d 'username=alice&password=alicepass1' $URL/login ;;
  loginlog)
    docker compose logs --no-log-prefix --tail 200 web | grep "POST /login" | tail -6 | sed -E 's/^[^[]*\[([^]]*)\].*" ([0-9]{3}) -.*/\1  結果 \2/' ;;
  hashes) dexec hashes ;;
  pwdemo) dexec pwdemo ;;
  certinfo) dexec certinfo ;;
  wire)
    case "${2:-}" in http|https) dexec wire "$2" ;; *) echo "使い方: ./labctl.sh wire http  または  ./labctl.sh wire https" ;; esac ;;
  cookie)
    show(){ grep -i '^set-cookie' | sed -E 's/(session=.{10})[^;]*/\1…（省略）/' | tr -d '\r' || true; }
    echo "--- HTTP（8871）のログインで返る Set-Cookie"
    curl -s -D - -o /dev/null -d 'username=alice&password=alicepass1' $URL/login | show
    echo "--- HTTPS（8872）のログインで返る Set-Cookie（-k は自己署名の証明書チェックを省く）"
    curl -sk -D - -o /dev/null -d 'username=alice&password=alicepass1' $TLSURL/login | show ;;
  authz)
    code(){ curl -s -o /dev/null -w '%{http_code}' "$@"; }
    ja=$(mktemp); jb=$(mktemp); trap 'rm -f $ja $jb' EXIT
    curl -s -c $ja -o /dev/null -d 'username=alice&password=alicepass1' $URL/login || true
    curl -s -c $jb -o /dev/null -d 'username=admin&password=adminpass3' $URL/login || true
    echo "未ログインで /admin を開く        → $(code $URL/admin)   （200 見える／302 ログイン画面へ／403 禁止）"
    echo "alice で /orders（自分の注文）    → $(code -b $ja $URL/orders)"
    n=$(curl -s -b $ja "$URL/orders?user_id=2" | grep -c 'デスクライト' || true)
    [ "$n" -gt 0 ] && echo "alice で /orders?user_id=2        → bob の注文（デスクライト）が見える" || echo "alice で /orders?user_id=2        → bob の注文は見えない"
    echo "alice で /admin を開く            → $(code -b $ja $URL/admin)"
    echo "admin で /admin を開く            → $(code -b $jb $URL/admin)" ;;
  mode) echo "いまの FIXES：$(docker compose exec -T web printenv FIXES)（空なら弱い版）" ;;
  search)   # 第6回：検索結果の商品名を一覧する（SQL インジェクション）。ページが正常でなければ結果の番号を出す
    t=$(mktemp); trap 'rm -f $t' EXIT
    c=$(curl -sG --data-urlencode "q=${2:-}" -o $t -w '%{http_code}' $URL/search)
    [ "$c" = 200 ] || echo "（結果 $c：ページがエラーになりました）"
    grep -o '<a href="/product/[0-9]*">[^<]*</a>' $t | sed 's/<[^>]*>//g' || true ;;
  reflect)  # 第6回：検索結果ページの見出しの、HTML の生の形を見る（XSS）
    curl -sG --data-urlencode "q=${2:-}" $URL/search | grep '検索結果' || true ;;
  review)   # 第6回：alice で商品1にレビューを投稿する（XSS・保存型）
    j=$(mktemp); trap 'rm -f $j' EXIT
    curl -s -c $j -o /dev/null -d 'username=alice&password=alicepass1' $URL/login || true
    curl -s -b $j -o /dev/null -w "投稿しました（結果 %{http_code}）\n" --data-urlencode "csrf_token=$(token $j)" --data-urlencode "body=${2:-}" $URL/product/1/review ;;
  reviews)  # 第6回：商品1のレビューの、HTML の生の形を見る
    curl -s $URL/product/1 | grep '^<p><b>' || true ;;
  count)    # 第6回：商品名カタログで語を数える（コマンドインジェクション）
    curl -sG --data-urlencode "word=${2:-}" -w "\n[結果 %{http_code}]\n" $URL/tools/count ;;
  guide)    # 第6回：利用ガイドを読む（パストラバーサル）
    curl -sG --data-urlencode "name=${2:-shipping.txt}" -w "\n[結果 %{http_code}]\n" $URL/guide ;;
  isolated) # 第6回：tools が外のネットワークへ出られない設定か確かめる
    echo "内部専用ネットワーク（Internal）：$(docker network inspect seclab_labinternal --format '{{.Internal}}')（true なら外へ出られない）" ;;
  idor)    # 第7回：alice が、自分の注文と他人（bob）の注文を見られるか
    ja=$(mktemp); t=$(mktemp); trap 'rm -f $ja $t' EXIT; login alice alicepass1 $ja
    echo "alice が自分の注文 /order/1                 → $(code -b $ja $URL/order/1)"
    c=$(curl -s -b $ja -o $t -w '%{http_code}' $URL/order/3)
    echo "alice が bob の注文 /order/3                 → $c $(grep -o '<td>[^<]*</td>' $t | head -1 | sed 's/<[^>]*>//g' | sed 's/^/（商品：/;s/$/）/' | grep -v '（商品：）' || true)"
    n=$(curl -s -b $ja "$URL/orders?user_id=2" | grep -c 'デスクライト' || true)
    [ "$n" -gt 0 ] && echo "alice が /orders?user_id=2                    → bob の注文が見える" || echo "alice が /orders?user_id=2                    → bob の注文は見えない" ;;
  profile)  # 第7回：alice の表示名を見る
    ja=$(mktemp); trap 'rm -f $ja' EXIT; login alice alicepass1 $ja
    echo "alice の表示名：$(dispname $ja)" ;;
  csrf)     # 第7回：別オリジンのページから送られたときと同じ形のリクエストを、curl で再現する（本物のブラウザは 8873 のページで）
    ja=$(mktemp); t=$(mktemp); trap 'rm -f $ja $t' EXIT; login alice alicepass1 $ja
    case "${2:-}" in
      attack)  echo "別オリジンの練習ページ（Origin: http://127.0.0.1:8873）から送られる形で、トークンなしで送る"
               c=$(curl -s -b $ja -o $t -w '%{http_code}' -H 'Origin: http://127.0.0.1:8873' -d 'display_name=CSRF-OK' $URL/profile) ;;
      notoken) echo "Origin を自分のサイトにして、トークンなしで送る（Origin の確認が無い古いブラウザや別の手段の想定）"
               c=$(curl -s -b $ja -o $t -w '%{http_code}' -H "Origin: $URL" -d 'display_name=CSRF-OK' $URL/profile) ;;
      noorigin) echo "Origin もトークンも付けずに送る（curl などブラウザ以外の想定）"
               c=$(curl -s -b $ja -o $t -w '%{http_code}' -d 'display_name=CSRF-OK' $URL/profile) ;;
      badtoken) echo "トークンに、ASCII でない文字を入れて送る（変な入力でも 500 でなく 403 になるか）"
               c=$(curl -s -b $ja -o $t -w '%{http_code}' -H "Origin: $URL" --data-urlencode 'csrf_token=あ' -d 'display_name=CSRF-OK' $URL/profile) ;;
      normal)  echo "普通の使い方：プロフィールの画面から（トークン付き）送る"
               c=$(curl -s -b $ja -o $t -w '%{http_code}' -H "Origin: $URL" --data-urlencode "csrf_token=$(token $ja)" -d 'display_name=Alice-Edited' $URL/profile) ;;
      *) echo "使い方: ./labctl.sh csrf attack | notoken | noorigin | badtoken | normal"; exit 0 ;;
    esac
    echo "結果 $c $(grep -o '^403.*' $t || true)   （302＝受け付けられた／403＝拒否された）"
    echo "alice の表示名：$(dispname $ja)" ;;
  session)  # 第7回：セッション管理
    ja=$(mktemp); jb=$(mktemp); trap 'rm -f $ja $jb' EXIT
    case "${2:-}" in
      cookie)  login alice alicepass1 $ja; echo "ログイン後の Cookie の中身："; dexec decode "$(sesval $ja)" ;;
      replay)  login alice alicepass1 $ja; cp $ja $jb
               echo "ログイン中の /orders                       → $(code -b $ja $URL/orders)"
               curl -s -b $ja -c $ja -o /dev/null $URL/logout || true
               echo "ログアウト後、コピーしておいた古い Cookie で /orders → $(code -b $jb $URL/orders)   （200＝まだ入れる／302＝ログイン画面へ）" ;;
      fixation) curl -s -c $ja -o /dev/null $URL/login || true
               if [ -n "$(sesval $ja)" ]; then echo "ログイン前の Cookie の中身："; dexec decode "$(sesval $ja)"; else echo "ログイン前の Cookie：なし（弱い版は、ID を持たない方式）"; fi
               cp $ja $jb
               curl -s -b $ja -c $ja -o /dev/null -d 'username=alice&password=alicepass1' $URL/login || true
               echo "ログイン後の Cookie の中身："; dexec decode "$(sesval $ja)"
               echo "ログイン前の古い Cookie で /orders          → $(code -b $jb $URL/orders)   （302＝ログイン前の ID では入れない）" ;;
      expire)  login alice alicepass1 $ja
               echo "ログイン中の /orders                       → $(code -b $ja $URL/orders)"
               dexec expire
               echo "時間が過ぎたあとの /orders                 → $(code -b $ja $URL/orders)   （200＝まだ入れる／302＝期限切れでログイン画面へ）" ;;
      list)    dexec sessions ;;
      *) echo "使い方: ./labctl.sh session cookie | replay | fixation | expire | list" ;;
    esac ;;
  ssrf)     # 第7回：URL を渡して、サーバーに取りに行かせる（練習用の内部サービスだけが相手）
    ja=$(mktemp); trap 'rm -f $ja' EXIT; login alice alicepass1 $ja
    curl -sG --data-urlencode "url=${2:-http://partner:5003/}" -b $ja -w "[結果 %{http_code}]\n" $URL/preview ;;
  upload)   # 第7回：小さな文字ファイル・画像を送って、保存されたものの返し方を見る
    kind=${2:-text}; who=${3:-alice}; ja=$(mktemp); d=$(mktemp -d); t=$(mktemp); trap 'rm -rf $ja $d $t' EXIT
    case $kind in
      text)    f=$d/memo.txt;  printf 'UPLOAD-MARKER from %s\n' "$who" > $f ;;
      html)    f=$d/memo.html; printf 'UPLOAD-MARKER (plain text, but named .html)\n' > $f ;;
      big)     f=$d/big.txt;   head -c 300000 /dev/zero | tr '\0' 'a' > $f ;;
      png)     f=$d/pixel.png; echo 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==' | base64 -d > $f ;;
      fakepng) f=$d/fake.png;  printf 'this is not a png\n' > $f ;;
      *) echo "使い方: ./labctl.sh upload text|html|big|png|fakepng [bob]"; exit 0 ;;
    esac
    login $who "$(case $who in bob) echo bobpass2;; *) echo alicepass1;; esac)" $ja
    c=$(curl -s -b $ja -o $t -w '%{http_code}' -F "csrf_token=$(token $ja)" -F "file=@$f" $URL/upload || true)
    echo "[結果 $c] $(grep -E '^(保存|[0-9]{3} )' $t | head -1 || true)"
    path=$(grep -o '/uploads/[^（]*' $t || true)
    if [ -n "$path" ]; then
      curl -s -D $d/h -o $d/b "$URL$path" || true
      echo "返すときの種類：$(grep -i '^content-type' $d/h | tr -d '\r')　／　$(grep -i '^x-content-type-options' $d/h | tr -d '\r' || true)"
      case "$(grep -i '^content-type' $d/h)" in *image/*) echo "中身：画像" ;; *) echo "中身の先頭：$(head -c 60 $d/b | head -1)" ;; esac
    fi ;;
  dev)      # 第8回：点検の道具（別の入れ物 seclab-secdev。練習アプリが止まっていても使える）
    run(){ docker compose --profile secdev run --rm -T secdev "$@"; }
    runnet(){ docker compose --profile secdev run --rm -T secdev-net "$@"; }
    t=${3:-}
    case "${2:-}" in
      build)   docker compose --profile secdev build secdev && echo "点検の道具を用意しました（イメージ seclab-secdev）" ;;
      show)    case $t in before|after) run cat -n sample/$t/coupon.py ;; *) echo "使い方: ./labctl.sh dev show before|after" ;; esac ;;
      diff)    run diff -u sample/before/coupon.py sample/after/coupon.py || true ;;
      bandit)  case $t in before|after) p=sample/$t ;; app) p=labapp ;; *) echo "使い方: ./labctl.sh dev bandit before|after|app"; exit 0 ;; esac
               out=$(run bandit -q -r $p -f custom --msg-template '{relpath}:{line}  {test_id} {severity}/{confidence}  {msg}' 2>/dev/null | cut -c1-150 || true)
               [ -n "$out" ] && echo "$out"; echo "（指摘の数：$(printf '%s' "$out" | grep -c . || true)）" ;;
      secrets) case $t in before|after) run sh -c "detect-secrets scan --all-files sample/$t | python secshow.py" ;; *) echo "使い方: ./labctl.sh dev secrets before|after" ;; esac ;;
      sbom)    case $t in before|after) run sh -c "cyclonedx-py requirements sample/$t/requirements.txt --of JSON 2>/dev/null | python sbomshow.py" ;; *) echo "使い方: ./labctl.sh dev sbom before|after" ;; esac ;;
      audit)   case $t in before|after) f=sample/$t/requirements.txt ;; lab) f=labapp/requirements.txt ;; *) echo "使い方: ./labctl.sh dev audit before|after|lab"; exit 0 ;; esac
               runnet sh -c "pip-audit -r $f --no-deps --disable-pip -f json 2>/dev/null | python auditshow.py" || echo "（問い合わせに失敗しました。インターネットにつながっているか確認）" ;;
      gate)    case $t in before|after) runnet sh gate.sh $t || echo "（終了コード $?）" ;; *) echo "使い方: ./labctl.sh dev gate before|after" ;; esac ;;
      *) echo "使い方: ./labctl.sh dev build | show | diff | bandit | secrets | sbom | audit | gate （詳しくは第8回の手順書）" ;;
    esac ;;
  srv)      # 第9回：練習用サーバー（別の入れ物 seclab-srv。ネットワークなし・公開ポートなし）
    sx(){ docker compose --profile srv exec -T srv "$@"; }
    up_srv(){ docker compose --profile srv up -d srv >/dev/null
              for _ in $(seq 1 30); do sx test -f /work/run/ready 2>/dev/null && return 0; sleep 1; done
              echo "起動に失敗しました。docker compose --profile srv logs srv を見てください"; return 1; }
    down_srv(){ docker compose --profile srv rm -sf srv >/dev/null 2>&1 || true; }
    case "${2:-}" in
      build) docker compose --profile srv build srv && echo "練習用サーバーを用意しました（イメージ seclab-srv）" ;;
      start) up_srv && echo "練習用サーバーを起動しました（弱い設定。ネットワークなし・公開ポートなし）" ;;
      stop)  down_srv; echo "練習用サーバーを止めて消しました（設定の変更も消えます）" ;;
      reset) down_srv; up_srv && echo "練習用サーバーを、弱い設定の初期状態で起動し直しました" ;;
      ports) sx audit.sh list ;;
      audit) sx audit.sh "${3:-all}" ;;
      svc)   sx svcctl "${3:-}" "${4:-}" "${5:-}" ;;
      exec)  shift 2; sx "$@" ;;
      ssh)   sx sshtry.sh "${3:-}" ;;
      fw)    case "${3:-}" in weak|good) sx python3 /opt/srvlab/fwcheck.py /opt/srvlab/fw/$3.rules ;; *) echo "使い方: ./labctl.sh srv fw weak|good" ;; esac ;;
      cloud) case "${3:-}" in
               show) sx cat -n /opt/srvlab/cloud/${4:-x}.json ;;
               lint) sx python3 /opt/srvlab/cloudlint.py /opt/srvlab/cloud/${4:-x}.json ;;
               *) echo "使い方: ./labctl.sh srv cloud show|lint iam-weak|iam-good|bucket-weak|bucket-good|sg-weak|sg-good" ;;
             esac ;;
      *) echo "使い方: ./labctl.sh srv build | start | stop | reset | ports | audit [ports|files|ssh] | svc | exec | ssh | fw | cloud（詳しくは第9回の手順書）" ;;
    esac ;;
  dyn)      # 第8回（余裕があれば）：動いている練習アプリに、外から入力を送って様子を見る（動的診断のごく簡単な例）
    ja=$(mktemp); trap 'rm -f $ja' EXIT; login alice alicepass1 $ja
    for h in content-security-policy server; do
      v=$(curl -sI $URL/ | grep -i "^$h" | tr -d '\r' || true); echo "ヘッダー $h：${v:-なし}"
    done
    echo "検索に ' を入れる   /search?q='      → $(code -G --data-urlencode "q='" $URL/search)   （500＝エラー画面。入力の扱いが雑なしるし）"
    echo "alice が bob の注文 /order/3         → $(code -b $ja $URL/order/3)   （200＝見えた。権限の確認がないしるし）" ;;
  check)
    code(){ curl -s -o /dev/null -w '%{http_code}' "$@"; }
    [ "$(code $URL/)" = 200 ] && echo "OK  商品一覧" || echo "NG  商品一覧"
    [ "$(code $URL/healthz)" = 200 ] && echo "OK  healthz" || echo "NG  healthz"
    j=$(mktemp); trap 'rm -f $j' EXIT
    curl -s -c $j -o /dev/null -d 'username=alice&password=alicepass1' $URL/login || true
    [ "$(code -b $j $URL/orders)" = 200 ] && echo "OK  ログインと注文履歴" || echo "NG  ログイン"
    [ "$(code -b $j $URL/profile)" = 200 ] && echo "OK  プロフィール" || echo "NG  プロフィール"
    [ "$(code -k $TLSURL/healthz)" = 200 ] && echo "OK  HTTPS（自己署名）" || echo "NG  HTTPS" ;;
  mon)      # 第10回：ログと監視の練習用の入れ物（別の入れ物 seclab-mon。ネットワークなし・公開ポートなし）
    mx(){ docker compose --profile mon exec -T mon "$@"; }
    up_mon(){ docker compose --profile mon up -d mon >/dev/null
              for _ in $(seq 1 30); do mx test -f /work/ready 2>/dev/null && return 0; sleep 1; done
              echo "起動に失敗しました。docker compose --profile mon logs mon を見てください"; return 1; }
    down_mon(){ docker compose --profile mon rm -sf mon >/dev/null 2>&1 || true; }
    case "${2:-}" in
      build) docker compose --profile mon build mon && echo "ログの練習用の入れ物を用意しました（イメージ seclab-mon）" ;;
      start) up_mon && echo "ログの練習用の入れ物を起動しました（ネットワークなし・公開ポートなし）" ;;
      stop)  down_mon; echo "ログの練習用の入れ物を止めて消しました（設定の変更も消えます）" ;;
      reset) down_mon; up_mon && echo "ログの練習用の入れ物を、初期状態で起動し直しました" ;;
      traffic) # 練習アプリ（8871）に、決まった7件のアクセスを送る（練習アプリだけが相手）
        curl -sf -o /dev/null $URL/healthz || { echo "練習アプリが起動していません。先に ./labctl.sh reset を実行してください"; exit 1; }
        ja=$(mktemp); trap 'rm -f $ja' EXIT
        curl -s -o /dev/null $URL/
        curl -s -o /dev/null "$URL/search?q=tea"
        curl -s -o /dev/null -d 'username=alice&password=wrong1' $URL/login
        curl -s -o /dev/null -d 'username=alice&password=wrong2' $URL/login
        curl -s -o /dev/null -c $ja -b $ja -d 'username=alice&password=alicepass1' $URL/login
        curl -s -o /dev/null -b $ja $URL/orders
        curl -s -o /dev/null -b $ja $URL/admin
        echo "練習アプリに7件のアクセスを送りました。次は ./labctl.sh mon applog" ;;
      applog) [ -n "$(docker compose ps --status running -q web)" ] || { echo "練習アプリが起動していません（止まったままだと古いログが残っています）。先に ./labctl.sh reset と mon traffic を実行してください"; exit 1; }
              docker compose logs --no-log-prefix web | sed 's/\x1b\[[0-9;]*m//g' | grep -E '"(GET|POST) ' | grep -vE '/healthz|/favicon' | cat -n ;;
      show|merge|conf|set|demo|scan|detect|chain) shift 1; mx mon.py "$@" ;;
      *) echo "使い方: ./labctl.sh mon build | start | stop | reset | traffic | applog | show | merge | conf | set | demo | scan | detect | chain（詳しくは第10回の手順書）" ;;
    esac ;;
  pat)      # 第11回：パッチ適用の練習用の入れ物（別の入れ物 seclab-pat。ネットワークなし・公開ポートなし）
    running(){ [ -n "$(docker compose --profile pat ps --status running -q pat)" ]; }
    px(){ running || { echo "パッチの練習用の入れ物が起動していません。先に ./labctl.sh pat start を実行してください"; exit 1; }
          docker compose --profile pat exec -T pat "$@"; }
    up_pat(){ docker compose --profile pat up -d pat >/dev/null
              for _ in $(seq 1 30); do docker compose --profile pat exec -T pat test -f /work/ready 2>/dev/null && return 0; sleep 1; done
              echo "起動に失敗しました。docker compose --profile pat logs pat を見てください"; return 1; }
    down_pat(){ docker compose --profile pat rm -sf pat >/dev/null 2>&1 || true; }
    case "${2:-}" in
      build) docker compose --profile pat build pat && echo "パッチの練習用の入れ物を用意しました（イメージ seclab-pat）" ;;
      start) up_pat && echo "パッチの練習用の入れ物を起動しました（版 1.0・ネットワークなし・公開ポートなし）" ;;
      stop)  down_pat; echo "パッチの練習用の入れ物を止めて消しました（更新も控えも消えます）" ;;
      reset) down_pat; up_pat && echo "パッチの練習用の入れ物を、版 1.0 の初期状態で起動し直しました" ;;
      assets|feed|match|notes|check|status|backup|update|rollback) shift 1; px pat.py "$@" ;;
      *) echo "使い方: ./labctl.sh pat build | start | stop | reset | assets | feed | match | notes | check | status | backup | update 版 | rollback（詳しくは第11回の手順書）" ;;
    esac ;;
  inc)      # 第12回：事故対応の総合演習の入れ物（別の入れ物 seclab-inc。ネットワークなし・公開ポートなし）
    running(){ [ -n "$(docker compose --profile inc ps --status running -q inc)" ]; }
    ix(){ running || { echo "事故対応の練習用の入れ物が起動していません。先に ./labctl.sh inc start を実行してください"; exit 1; }
          docker compose --profile inc exec -T inc "$@"; }
    up_inc(){ docker compose --profile inc up -d inc >/dev/null
              for _ in $(seq 1 30); do docker compose --profile inc exec -T inc test -f /work/ready 2>/dev/null && return 0; sleep 1; done
              echo "起動に失敗しました。docker compose --profile inc logs inc を見てください"; return 1; }
    down_inc(){ docker compose --profile inc rm -sf inc >/dev/null 2>&1 || true; }
    case "${2:-}" in
      build) docker compose --profile inc build inc && echo "事故対応の練習用の入れ物を用意しました（イメージ seclab-inc）" ;;
      start) up_inc && echo "事故対応の練習用の入れ物を起動しました（ネットワークなし・公開ポートなし）" ;;
      stop)  down_inc; echo "事故対応の練習用の入れ物を止めて消しました（控え・遮断・ロックの記録も消えます）" ;;
      reset) down_inc; up_inc && echo "事故対応の練習用の入れ物を、事故の直後の初期状態で起動し直しました" ;;
      who|trace|evidence|verify|contain) shift 1; ix inc.py "$@" ;;
      fixcheck|recover|report) # 練習アプリ（8871）に、事故と同じ種類の「弱点が残っているか」の確認を、実行のたびに行う（自分の練習アプリだけ）
        running || { echo "事故対応の練習用の入れ物が起動していません。先に ./labctl.sh inc start を実行してください"; exit 1; }
        verbose=0; [ "$2" = fixcheck ] && verbose=1
        say(){ [ "$verbose" = 1 ] && echo "$@" || true; }
        n=-1
        if ! curl -sf -o /dev/null $URL/healthz; then
          echo "（練習アプリが起動していません。弱点の修正は確認できないので『未確認』として扱います。./labctl.sh start で起動してください）"
        else
          ja=$(mktemp); t=$(mktemp); trap 'rm -f $ja $t' EXIT; login alice alicepass1 $ja
          if [ "$(code -b $ja $URL/profile)" != 200 ]; then
            echo "（alice でログインできません。弱点の確認ができないので『未確認』として扱います。./labctl.sh reset で初期状態に戻してください）"
          else
            n=0
            a=$(code $URL/admin)
            if [ "$a" = 200 ]; then say "未ログインで /admin            → $a  未対応（管理画面が見える）"; n=$((n+1)); else say "未ログインで /admin            → $a  対応済み"; fi
            m=$(curl -s -b $ja "$URL/orders?user_id=2" | grep -c 'デスクライト' || true)
            if [ "$m" -gt 0 ]; then say "alice で /orders?user_id=2     → bob の注文が見える  未対応"; n=$((n+1)); else say "alice で /orders?user_id=2     → 見えない  対応済み"; fi
            o=$(code -b $ja $URL/order/3)
            if [ "$o" = 200 ]; then say "alice で /order/3              → $o  未対応（他人の注文の詳細が見える）"; n=$((n+1)); else say "alice で /order/3              → $o  対応済み"; fi
          fi
        fi
        if [ "$n" = 0 ]; then ix inc.py markfixed 1; else ix inc.py markfixed 0; fi
        if [ "$verbose" = 1 ]; then
          if [ "$n" = 0 ]; then echo "結果：すべて対応済み"; elif [ "$n" -gt 0 ]; then echo "結果：未対応が $n 件あります"; else echo "結果：確認できませんでした"; fi
        else
          shift 1; ix inc.py "$@"
        fi ;;
      *) echo "使い方: ./labctl.sh inc build | start | stop | reset | who | trace IP | evidence | verify | contain | fixcheck | recover | report（詳しくは第12回の手順書）" ;;
    esac ;;
  *) sed -n '2,25p' "$0" ;;
esac
