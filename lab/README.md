# 練習アプリ「まなびストア」（lab）

講座全体で使う、架空の小さな通販サイトです（Python + Flask + SQLite、Docker Compose）。**教材のために弱点をわざと入れてあります。自分のPCの中だけで動かし、他人に公開しないでください。**

## 使い方（WSL の Ubuntu で）
```bash
cd <置いた場所>/security-course/lab   # WSL では /mnt/c/... の形になることがある
./labctl.sh start    # 起動（初回は数分）→ http://localhost:8871
./labctl.sh check    # 動作確認
./labctl.sh tables   # DB の表の名前とユーザー数
./labctl.sh tryfail  # 第2回：alice に間違ったパスワードを送る（既定5回・最大6回）
./labctl.sh loginlog # 第2回：ログインの記録の直近6件（時刻と結果コード）
./labctl.sh hashes   # 第3回：DB に保存されたパスワードの形
./labctl.sh pwdemo   # 第3回：同じ文字列のハッシュ比較と計算時間（SHA-256 と Argon2id）
./labctl.sh wire http|https  # 第3回：通信の途中の人から何が見えるか（コンテナの中だけの実験）
./labctl.sh certinfo # 第3回：HTTPS の証明書の中身
./labctl.sh cookie   # 第3回：Set-Cookie の属性を HTTP と HTTPS で比べる
./labctl.sh authz    # 第3回：未ログイン・alice・admin の結果を並べて認証と認可を見る
./labctl.sh mode     # 第6回：いまの FIXES（弱い版か直した版か）
./labctl.sh search 語 / reflect 語 / review 本文 / reviews   # 第6回：SQL・XSS の入力と結果を見る
./labctl.sh count 語 / guide 名前 / isolated   # 第6回：コマンド・パスの入力と結果、tools の隔離の確認
./labctl.sh idor / profile / csrf attack|notoken|normal   # 第7回：認可（IDOR）・CSRF の確認（引数なしで使い方が出る）
./labctl.sh session cookie|replay|fixation|expire|list    # 第7回：セッション管理の確認
./labctl.sh ssrf URL / upload text|html|big|png|fakepng [bob]   # 第7回（余裕があれば）：SSRF とアップロード
./labctl.sh dev build / show|diff / bandit|secrets|sbom|audit|gate before|after   # 第8回：点検の道具（別の入れ物 seclab-secdev）。dyn は余裕があれば
./labctl.sh srv build|start|stop|reset / ports / audit [ports|files|ssh] / svc / exec / ssh / fw / cloud   # 第9回：練習用サーバー（別の入れ物 seclab-srv）
./labctl.sh mon build|start|stop|reset / traffic / applog / show|merge|conf|set|demo|scan|detect|chain   # 第10回：ログと監視の練習用（別の入れ物 seclab-mon）
./labctl.sh pat build|start|stop|reset / assets|feed|match|notes / check|status|backup|update 版|rollback [all|program]   # 第11回：パッチ適用の練習用（別の入れ物 seclab-pat）
./labctl.sh inc build|start|stop|reset / who|trace IP|evidence|verify|contain|fixcheck|recover|report   # 第12回：事故対応の総合演習（別の入れ物 seclab-inc）
./labctl.sh reset    # データごと初期状態に戻す
./labctl.sh stop     # 停止（作業が終わったら必ず）
FIXES=sqli,xss ./labctl.sh start   # 直した版で起動（第6回以降。名前は下の表）
```

- `stop` のあと `docker ps -a` でコンテナが `Exited (143)` と出るのは、停止の合図（SIGTERM）で終わった正常な状態です
- tools（第6回）は公開ポートなし・外へ出られない内部専用ネットワークだけ（web が中継）。弱点入りなので、**このアプリはどこにも公開しない**（本番や共有サーバーに置かない）
- 公開ポートは **`127.0.0.1` の 8871（HTTP）・8872（HTTPS・第3回）・8873（第7回の「別オリジンの練習ページ」）だけ**（自分のPCからのみ）。8870 番台を本講座で使い、8765・8443 は別講座が使うので避ける
- 第7回の追加：`evil`（CSRF の「別オリジンの練習ページ」。害のない表示名の書き換えだけ。8873）、`partner`・`internal`（SSRF の練習相手。公開ポートなし・外へ出られない内部専用ネットワークだけ・架空の目印の文字を返すだけ）。どれも一般ユーザー・特権なし・PC のフォルダ共有なし。**ブラウザで CSRF を試すときは、練習アプリを `http://127.0.0.1:8871`、別のサイトを `http://127.0.0.1:8873`（同じサイト扱い）と `http://localhost:8873`（別サイト扱い）で開く**（理由は第7回の手順書）
- HTTPS は自己署名の証明書です。**証明書と秘密鍵は起動のたびにコンテナのメモリ上（`/tmp`）に作り、読み込んだらすぐ消します**。教材フォルダにもPCにも残らず、PC に登録する必要もありません（`curl -k` で検証を省いて使う）
- 「通信の中身を見る」実験（`wire`）は、コンテナの中の小さな中継プログラムが、流れるバイト列を写し取るだけです。パケットキャプチャ（特権が必要）は使いません
- コンテナは一般ユーザー（appuser）で動き、特権・PC のフォルダ共有なし（データはDocker のボリューム（実際の名前は `seclab_seclab-data`））
- すべて架空データ。練習用アカウントは下表（本番では絶対に使わない値です）

| ユーザー | パスワード | 役割 |
|---|---|---|
| alice | alicepass1 | 一般 |
| bob | bobpass2 | 一般 |
| admin | adminpass3 | 管理者 |

## 作りの要点（教材や lab を足す人向け）
- 本体は `app/app.py` 1ファイル、画面は `app/templates/`、データは SQLite（`/data/store.db`、初回起動時に自動作成）
- **弱点の切り替え**：コード中の `fixed("名前")` が真なら「直した版」で動く。環境変数 `FIXES`（カンマ区切り、`all` で全部）で指定する。**新しい弱点は、弱い書き方を既定にして `fixed()` の分岐で直し方を書く**。前の回の手順は壊さない
- 画面・URL・初期データ（商品6件、注文4件、レビュー2件）は第1回の手順書が前提なので、変えない。足すだけにする
- `labctl.sh reset` で初期データに戻る（手順書の注文番号などが再現する）

## 現在入っている弱点
| 名前 | 場所 | 内容 | 扱う回 |
|---|---|---|---|
| sqli | `/search?q=` | 検索語を SQL に連結 | 6 |
| xss | `/search?q=`、商品のレビュー | 入力をエスケープせず表示 | 6 |
| price | `POST /order` | 画面から送られた価格を信用 | 1・7 |
| idor | `/orders?user_id=` | 他人の ID を指定すると他人の注文が見える | 1・3（見るだけ）・7 |
| admin | `/admin` | ログインなしで管理画面が見える（直した版：未ログインはログイン画面へ、管理者以外は 403） | 1・3・5・7 |
| pwhash | ログイン・DB | パスワードは塩なし SHA-256。直した版は Argon2id（OWASP の最小構成：19 MiB・2回・並列1）。古い形式の人は、次にログインしたとき自動で置き換わる | 3 |
| cookie | ログイン後の Cookie | HttpOnly・SameSite・Secure が付かない。直した版は HttpOnly と SameSite=Lax、HTTPS 側（8872）では Secure も付く | 3・7 |
| cmdi | `/tools/count?word=`（別コンテナ tools） | 入力を文字列でシェルに渡す。直した版：許可リスト＋シェルを通さず引数を分ける。tools は内部専用ネットワーク（外へ出られない）・読み取り専用・一般ユーザー | 6 |
| path | `/guide?name=` | 入力をそのままパスにつなげる。直した版：realpath＋commonpath で決めたフォルダの中か確認 | 6 |
| csp | 全ページの応答 | 直した版で Content-Security-Policy を付ける（XSS は直さない補助の層） | 6 |
| idor（追加） | `/order/<注文番号>` | ログインしていれば他人の注文番号でも詳細が見える。直した版：注文の持ち主（か管理者）以外は 403 | 7 |
| csrf | `POST /profile`（表示名の変更）ほか、ログイン後の POST すべて | 弱い版は Cookie が付いていれば本人の操作とみなす。直した版：フォームの隠しトークン＋ Origin の許可リスト（ログインの POST は対象外）。`FIXES=all` では、トークンのない curl の `POST /order` なども 403 になる | 7 |
| session | ログイン・ログアウト・期限 | 直した版：ランダムな ID＋サーバー側の表（ID のハッシュを保存）。ログイン時に ID を作り直す／ログアウトでサーバー側から消す／30分操作がないか作成から8時間で期限切れ（`SESSION_IDLE`・`SESSION_ABS` の秒数で変えられる）。弱い版（既定）は第3回の説明どおり署名つき Cookie に uid を入れる方式 | 7 |
| ssrf | `/preview?url=`（ログイン必須） | 弱い版は、どの宛先にもサーバーが取りに行く。直した版：scheme・ホスト名・ポートが許可した組（`http://partner:5003`）と完全に一致するときだけ。転送（リダイレクト）は追わない | 7（余裕があれば） |
| upload | `/upload`・`/uploads/名前` | 弱い版：送られた名前のまま保存・種類も大きさも確かめない・拡張子から種類を決めて返す。直した版：txt と png だけ・100 KiB まで・中身を確認・保存名はサーバーが決める・種類は保存名から決め `nosniff` を付ける | 7（余裕があれば） |
| （未対応） | ログイン | ログイン試行の回数制限なし（第2回で扱った）。署名鍵はコードに書かれたダミー（実運用では秘密に管理し、定期的に変える）。CORS の設定は lab になく、第7回はスライドだけ | 8 |

第6回では sqli・xss・cmdi・path・csp を使います（`FIXES=sqli,xss` のように個別に指定でき、`all` で全部）。第1回で使うのは price・idor・admin・xss（レビュー）の4つです。第7回では idor・admin・cookie に加えて csrf・session（必須）、ssrf・upload（余裕があれば）を `FIXES=名前` で直して「攻撃が効かなくなること」を確かめます。

- 注意：外へ出られない内部専用ネットワークだけにつながるのは tools・partner・internal です。web・tls・evil は通常のネットワークにもつながり、**web は SSRF の弱い版（`/preview`）では外にもつながり得ます**。手順書にある URL 以外は試さないでください
- `FIXES=session` で作った `sessions` 表は、`reset` で消えます（`start` だけでは残る）。第1回の `tables` が5つになったら `reset` してください

- 第8回の追加：`secdev/`（点検の道具だけの入れ物。Bandit・pip-audit・cyclonedx-bom・detect-secrets を版固定で入れる。`compose.yml` の `profiles: ["secdev"]` なので、通常の `start`／`reset` では作られず、第1〜7回の手順に影響しない）。公開ポートなし・PC のフォルダ共有なし・読み取り専用・一般ユーザー。`secdev` はネットワークなし（`network_mode: none`）、`secdev-net`（`audit`・`gate` が使う）だけが脆弱性の情報を調べにインターネットへ出る（同じ Compose の通常のネットワークにもつながる作りなので、`audit`・`gate` 以外の用途には使わない）。点検の対象（`secdev/sample/before|after`＝クーポン機能の弱い版・直した版）は入れ物の中にコピーされ、`app/*.py` も点検の題材として入る。道具のイメージは `docker image rm seclab-secdev` で消せる（`reset` では消えない）
- 第9回の追加：`srv/`（練習用サーバーの入れ物 `seclab-srv`。約150MB。OpenSSH・iproute2 入りで、イメージ内のホスト鍵は消してある）。`compose.yml` の `profiles: ["srv"]` なので、通常の `start`／`reset` では作られず、第1〜8回の手順に影響しない。`network_mode: none`（ネットワークなし）・公開ポートなし・PC のフォルダ共有なし・読み取り専用・一般ユーザー（uid 10003）・`cap_drop: [ALL]`・`no-new-privileges`。弱い設定の練習データと一般ユーザーで動く sshd（入れ物の中の 127.0.0.1:2222）は、メモリ上の `/work` に起動のたびに作る（`srv stop` で消える）。FW の規則（`fw`）とクラウドの設定例（`cloud`）は**読んで点検するだけ**で、適用・接続はしない。イメージは `docker image rm seclab-srv` で消せる
- 第10回の追加：`monsrv/`（ログと監視の練習用の入れ物 `seclab-mon`。Python だけの小さなイメージ。約120MB・uid/gid 10004）。`compose.yml` の `profiles: ["mon"]` なので、通常の `start`／`reset` では作られず、第1〜9回の手順に影響しない。`network_mode: none`・公開ポートなし・PC のフォルダ共有なし・読み取り専用・一般ユーザー（uid 10004）・`cap_drop: [ALL]`・`no-new-privileges`。架空のログ（`monsrv/files/sample/`）と、設定・1週間分のログ・通知ファイルは、メモリ上の `/work` に起動のたびに作る（`mon stop` で消える）。通知は画面と `/work/alerts/` に出すだけで外へは送らない。`mon traffic`・`mon applog` だけは練習アプリ（8871）にアクセスを送り、そのログを読む（アプリ本体は変更していない）。イメージは `docker image rm seclab-mon` で消せる
- 第11回の追加：`patsrv/`（パッチ適用の練習用の入れ物 `seclab-pat`。Python だけの小さなイメージ・uid/gid 10005）。`compose.yml` の `profiles: ["pat"]` なので、通常の `start`／`reset` では作られず、第1〜10回の手順に影響しない。`network_mode: none`・公開ポートなし・PC のフォルダ共有なし・読み取り専用・一般ユーザー・特権なし。中の小さな在庫サービスの版 1.0／1.1／1.2 は、講座が書いた無害なプログラム（本物の弱点のあるソフトは入っていない。版 1.2 はわざと動作に不具合がある）。`pat check` は、サービスを入れ物の中の 127.0.0.1 だけで一時的に起動して試し、すぐ止める。架空の資産・脆弱性情報（`練習-001`〜`005`）は `pat.py` の中のデータ。`pat stop` で止めて消す（`labctl.sh stop` では止まらない）
- 第12回の追加：`incsrv/`（事故対応の総合演習の入れ物 `seclab-inc`。Python だけの小さなイメージ・uid/gid 10006）。`compose.yml` の `profiles: ["inc"]` なので、通常の `start`／`reset` では作られず、第1〜11回の手順に影響しない。`network_mode: none`・公開ポートなし・PC のフォルダ共有なし・読み取り専用・一般ユーザー・`cap_drop: [ALL]`・`no-new-privileges`。架空のログ（`incsrv/files/sample/`。IP は文書用の範囲）は原本として読み取り専用、控え・遮断・ロックの記録はメモリ上の `/work` だけ（`inc stop` で消える。遮断・ロックは記録だけで実際の通信は止めない）。`inc fixcheck`・`inc recover`・`inc report` は、実行のたびに練習アプリ（8871）へ、第7回と同じ種類の確認（alice でのログイン・未ログインの `/admin`・alice での他人の注文）を、`labctl.sh`（ホスト側）から行う（入れ物はネットワークなしのまま。アプリ本体は変更していない。止まっている・ログインできない・弱い版のときは成功と表示しない）。`contain` は、疑う動きのない IP や、疑う IP から成功していない利用者は止めない。`labctl.sh stop` では止まらない。イメージは `docker image rm seclab-inc` で消せる
- 注意：`secdev/sample/before` の `FAKE-…`・`dummy-…` は、一目で偽物とわかる練習用の値です。`app/requirements.txt` の部品は第1〜7回の手順を変えないため更新していない（`dev audit lab` で既知の弱点が出ることがある）
