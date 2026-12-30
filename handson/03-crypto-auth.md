# 第3回 ハンズオン：ハッシュと暗号、HTTPS、パスワード保存、Cookie、認証と認可を手で確かめる（必須だけで約85分）

**時間の内訳（必須）**：準備3分／パート1 15分／パート2 12分／パート3 15分／パート4 8分／パート5 10分／演習 20分／後片付け2分 ＝ **85分**。
見出しに「（余裕があれば）」とある手順・演習は、**宿題か次回の冒頭**でよい内容です（全部やると＋約40分）。必須だけでも、目的の5つはすべて満たせます。

スライド：[../slides/03-crypto-auth.html](../slides/03-crypto-auth.html)（約40分）　解答：[03-crypto-auth-answers.md](03-crypto-auth-answers.md)

> ⚠️ **練習の約束**：操作するのは**自分のPCの練習アプリ「まなびストア」だけ**です。許可のない相手のサイトやサーバーに試すと、不正アクセス禁止法などに触れるおそれがあります。この回では、パスワードを当てる道具や単語リストは**使いません**（同じ入力が同じ値になること、計算時間の差を見るだけです）。

## 用語メモ（初めて出る言葉）
- **ハッシュ**：データから決まった長さの「指紋」を作る一方向の計算。元には戻せない　**塩（salt）**：パスワードごとに混ぜるランダムなデータ（パート3で詳しく）
- **暗号化／復号**：鍵で読めなくする／鍵で元に戻す　**共通鍵**：閉じるのも開けるのも同じ鍵　**公開鍵・秘密鍵**：ペアの鍵。公開鍵は配ってよい
- **電子署名**：秘密鍵で「署名」を作り、公開鍵で「検証」する。データを隠すのではなく、「持ち主が作り、変更されていない」ことの証拠にする
- **証明書**：「この公開鍵はこの名前の持ち主のもの」と認証局が署名したもの　**自己署名**：自分で自分に署名した証明書（練習用）
- **TLS**：通信を暗号化する仕組み。HTTP を TLS で包んだものが **HTTPS**　**暗号スイート**：使う暗号の組み合わせの名前　**SNI**：最初のあいさつに入る「接続先の名前」
- **16進数**：0〜9 と a〜f で数を表す書き方（ハッシュの値の表示に使う）
- **Cookie**：ブラウザが覚えておく小さなデータ。ログイン状態の目印を入れる　**HttpOnly**：JavaScript から読めない　**Secure**：HTTPS のときだけ送る　**SameSite**：他のサイトから来たリクエストへの Cookie の送り方を制限する
- **認証**：あなたは誰か確かめる　**認可**：その操作をしてよいか判断する　**MFA**：パスワード＋もう1つで確かめる　**パスキー**：パスワードの代わりに、端末の鍵と署名でログインする方式
- **XSS**：ページに悪い JavaScript を入れられる弱点（第6回）　**CSRF**：ログイン中の人に、他のサイト経由で勝手な操作をさせる攻撃（第7回）
- **ステータスコード**：200＝成功、302＝別の画面へ移動（ログイン成功でも使う）、403＝禁止
- **Argon2id**：パスワード保存用の「わざと遅い」ハッシュ　**1マイクロ秒**＝100万分の1秒、**1ミリ秒**＝1000分の1秒

## 作業場所とつまずき
1. スタートメニューで「Ubuntu」（WSL）を開く
2. 教材フォルダの `lab` に移動する。例：`cd /mnt/c/Users/自分の名前/security-course/lab`（自分の置き場所に読み替える）
3. `pwd` で場所、`ls` で中身を確認する。`labctl.sh` が見えれば OK

| つまずき | 確認すること |
|---|---|
| `docker: command not found` / 接続できない | Docker を起動しているか。`docker compose version` が動くか |
| `permission denied` | `sudo ./labctl.sh start`、または自分のユーザーを docker グループに入れる |
| ポート 8871／8872 が使用中 | `./labctl.sh stop` で止めてから再実行 |
| `openssl: command not found` | `sudo apt install openssl`（Ubuntu には通常入っています） |
| 1-5 で `-rawin` のエラー | `openssl version` が 3.0 以上か確認（Ubuntu 22.04 以降。古い版では使えません） |
| 結果が `000` や空 | `./labctl.sh check` で確認。HTTP は `http://`、HTTPS は `https://`（アドレスの先頭を間違えない） |
| 結果が書いてあるものと違う | パート3の最初の `reset` からやり直す。**`FIXES` は `start` ではデータを消さない**（DB に残ったパスワードの形はそのまま） |

## 目的
1. エンコード・ハッシュ・暗号化・電子署名の違いを、**実際に動かして**説明できる
2. HTTP では通信の中身が丸見え、HTTPS では読めないことを確かめ、HTTPS が**守らないもの**も言える
3. パスワードの保存が、塩なし SHA-256 から Argon2id に変わると**何が変わるか**を数字と画面で言える
4. Cookie の属性（HttpOnly・Secure・SameSite）の有無を確かめられる
5. 認証（ログインできる）と認可（してよい）が別であることを画面で確かめられる

---

# 準備：練習アプリを起動（約3分）
```bash
cd <置いた場所>/security-course/lab
./labctl.sh reset
./labctl.sh check
```
**期待される結果**：表示された行がすべて `OK`（商品一覧・healthz・ログインと注文履歴・HTTPS（自己署名）など。今後 lab に機能が増えると行が増えることがあります）。HTTP は `http://localhost:8871`、HTTPS は `https://localhost:8872` です（**どちらも自分のPCからだけ**開けます）。

---

# パート1：ハッシュ・暗号化・電子署名を、コマンドで試す（約15分）
練習用の作業フォルダを作ります（最後に消します）。
```bash
mkdir -p /tmp/sec3 && cd /tmp/sec3
```

## 1-1 エンコード（Base64）は誰でも戻せる
```bash
echo -n 'alicepass1' | base64
echo 'YWxpY2VwYXNzMQ==' | base64 -d
```
**期待される結果**：1行目は `YWxpY2VwYXNzMQ==`、2行目は `alicepass1`（`echo -n` は改行を付けない指定）。鍵なしで戻せた＝暗号ではありません。

## 1-2 ハッシュ：同じ入力は同じ値、1文字違えば別物
```bash
echo -n 'hello' | sha256sum
echo -n 'hellp' | sha256sum
echo -n 'hello' | sha256sum
```
**期待される結果**：1行目と3行目は同じ（`2cf24dba…9824`）。2行目は**まったく別の値**。どれも64文字（256ビット）の16進数。

## 1-3 共通鍵で暗号化し、同じ鍵で戻す（余裕があれば・約4分）
```bash
printf 'memo-secret-123' > memo.txt
openssl enc -aes-256-cbc -pbkdf2 -salt -in memo.txt -out memo.enc -pass pass:practice-key-1
openssl enc -aes-256-cbc -pbkdf2 -salt -in memo.txt -out memo2.enc -pass pass:practice-key-1
cmp memo.enc memo2.enc | head -1
openssl enc -d -aes-256-cbc -pbkdf2 -in memo.enc -pass pass:practice-key-1
```
**期待される結果**：`cmp`（2つのファイルを比べるコマンド）が `differ`（違う）と出る。同じメモ・同じ鍵でも、毎回ランダムな塩（あとのパート3で詳しく）が入るので暗号文が違うため。最後の復号で `memo-secret-123` が出る。

> `-pass pass:…` のようにパスワードをコマンドに書く方法は、**練習専用**です（履歴やプロセス一覧に残るため、本物の鍵には使いません）。`aes-256-cbc` は、改ざんを検知できない使い方です。CRYPTREC の暗号リストに載っている方式でも、使い方によって安全さは変わります。実際の通信や保存では、改ざんも検知できる方式（AES-GCM など）をライブラリ経由で使います（いまは意味を覚えなくて構いません）。

## 1-4 違う鍵では戻せない（余裕があれば・約3分）
```bash
openssl enc -d -aes-256-cbc -pbkdf2 -in memo.enc -pass pass:wrong-key-2; echo " 終了コード=$?"
```
**確認すること**：元の文章 `memo-secret-123` が**出ない**こと。ふつうは `bad decrypt` というエラーと `終了コード=1` が出ます（まれにエラーにならず意味のない文字が出ますが、どちらでも元には戻りません）。

## 1-5 公開鍵ペアを作り、電子署名を付けて確かめる
```bash
openssl genpkey -algorithm ed25519 -out key.pem
openssl pkey -in key.pem -pubout -out pub.pem
openssl pkeyutl -sign -inkey key.pem -rawin -in memo.txt -out memo.sig
openssl pkeyutl -verify -pubin -inkey pub.pem -rawin -in memo.txt -sigfile memo.sig
```
※ 1-3 を飛ばした人は、先に `printf 'memo-secret-123' > memo.txt` を実行してください。`-rawin` は「元のデータをそのまま渡す」指定で、細部は気にしなくて構いません。

**期待される結果**：最後に `Signature Verified Successfully`（`key.pem` が秘密鍵、`pub.pem` が公開鍵。**署名は秘密鍵で作り、公開鍵で検証する**。メモの中身は隠されない）。次に、メモを**1文字だけ**変えて確かめます。
```bash
printf 'memo-secret-124' > memo.txt
openssl pkeyutl -verify -pubin -inkey pub.pem -rawin -in memo.txt -sigfile memo.sig
```
**期待される結果**：`Signature Verification Failure`。1文字の変更が検出されました。

後片付け：
```bash
cd ~ && rm -rf /tmp/sec3
```

---

# パート2：HTTP の通信と、HTTPS の通信を見比べる（約12分）
**仕組み**：配達の途中で手紙を開けて読む人の役を、練習アプリのコンテナの中の小さな中継プログラムにやらせます。ログイン（alice のパスワードを送る）の通信が流れる様子を**写し取って**表示します。PC の通信を覗くわけではなく、特別な権限も使いません。

## 2-1 HTTP（暗号化なし）
```bash
./labctl.sh wire http
```
**期待される結果**：`POST /login` と、本文の `username=alice&password=alicepass1` がそのまま読める。返事に `Set-Cookie: session=…` も読める。最後のまとめが「パスワードが読める？ **はい（丸見え）**」「Cookie が読める？ **はい（丸見え）**」。

## 2-2 HTTPS（TLS で暗号化）
```bash
./labctl.sh wire https
```
**期待される結果**：`使われた TLS： TLSv1.3` と暗号スイート名（例：`TLS_AES_256_GCM_SHA384`）。「送った内容」は読めない文字の並び（16進数と `...`）。まとめが「パスワードが読める？ **いいえ**」「Cookie が読める？ **いいえ**」。ただし「接続先の名前（SNI: localhost）」は**見える**（最初のあいさつは暗号化されない）。

> HTTPS で**見えなくなった**ことと、**見えてしまう**ことの両方を押さえましょう（演習3で使います）。

## 2-3 証明書の中身を見る（余裕があれば・約4分）
```bash
./labctl.sh certinfo
```
**期待される結果**：持ち主（subject）と発行者（issuer）が**同じ**で「自己署名？ True」。有効期間は約7日。最後に「OS の信頼リストで検証：失敗 → self-signed certificate」。信頼できる認証局が署名していないので、ブラウザや curl は警告を出します。

> 証明書と秘密鍵は、起動のたびに**コンテナのメモリ上だけ**で作られ、教材フォルダにもPCにも残りません。**PC に証明書を登録（インストール）する必要はありません**。

## 2-4 curl で「警告」と「検証を省く」を比べる（余裕があれば・約4分）
```bash
curl -sS https://127.0.0.1:8872/healthz; echo " 終了コード=$?"
curl -sSk https://127.0.0.1:8872/healthz; echo " 終了コード=$?"
```
**期待される結果**：1回目は `curl: (60) SSL certificate problem: self-signed certificate` と `終了コード=60`。2回目（`-k`＝検証を省く）は `ok`。**`-k` は練習アプリ専用**です。本物のサイトに付けると、偽サイトに気づけなくなります。

（任意：ブラウザで `https://localhost:8872` を開くと警告が出ます。続行は練習アプリでだけ。証明書は登録しません。）

---

# パート3：パスワードの保存を、塩なし SHA-256 から遅いハッシュに替える（約15分）
**最初に1回だけ `reset`**（DB を初期状態に戻し、保存の形を塩なし SHA-256 にそろえる）。途中で保存の形を変えるときだけ、もう一度 `reset` を使います。**パート3は、この `reset` から始めればやり直しても同じ結果になります。**
```bash
./labctl.sh reset
```

## 3-1 いまの保存形式（塩なし SHA-256）を見る　【状態：塩なし SHA-256】
```bash
./labctl.sh hashes
echo -n 'alicepass1' | sha256sum
```
**期待される結果**：3人とも「SHA-256（塩なし）」で、alice の値は `89ca3749706a4fae31e0…`。2行目に alice の練習用パスワードを同じ計算にかけると、**DB の値と同じ**になる（`89ca3749…`）。同じパスワードは必ず同じ値になる、という弱点です。

## 3-2 同じ文字列の値と、計算時間を比べる　【状態：塩なし SHA-256】
```bash
./labctl.sh pwdemo
```
**期待される結果**：SHA-256 は2回とも**同じ**（`同じ？ True`）。Argon2id は2回で**違う**（`同じ？ False`。`$argon2id$v=19$m=19456,t=2,p=1$` の後ろに塩が入る）。計算時間は SHA-256 が約 1 マイクロ秒未満、Argon2id が十数〜数十ミリ秒で、**数万倍**の差（数字はPCで変わります）。

> Argon2id は「メモリを多く使い、何度も繰り返す」計算です。ログイン1回なら気になりませんが、**盗んだデータを大量に試す側**は、時間もメモリも大きく食います。

## 3-3 ログインを試す時間（第2回の tryfail と同じ）　【状態：塩なし SHA-256】
```bash
./labctl.sh tryfail 3
```
**期待される結果**：どれも数ミリ秒（`0.00…` 秒台）。控えておきます。

## 3-4 遅いハッシュ（Argon2id）に切り替える　【状態：→ Argon2id】
`FIXES=pwhash` で、DB を作り直して起動します（保存されるパスワードの形が変わるため、`reset` が必要）。
```bash
FIXES=pwhash ./labctl.sh reset
./labctl.sh hashes
./labctl.sh tryfail 3
./labctl.sh check
```
**期待される結果**：`hashes` が3人とも「Argon2id（塩つき）」で `$argon2id$v=19$m=19456,t=2,p=1$…`。`tryfail` の時間が 3-3 の**約5〜10倍**（0.02〜0.04 秒）になり、最後の正しいパスワードは `302`（ログイン成功）。`check` は全行 `OK`。ユーザーの使い心地はほぼ変わらず、保存の強さだけが上がりました。

> 設定値（メモリ 19 MiB・反復 2・並列 1）は OWASP の最小構成の1つです（同じ強さの組み合わせは複数あります）。**本番では最新の資料で確かめ、サーバーの性能に合わせて決めます。**

## 3-5 すでにあるデータは、どうなる？（余裕があれば・約8分）
```bash
./labctl.sh reset
FIXES=pwhash ./labctl.sh start
./labctl.sh hashes
./labctl.sh tryfail 1
./labctl.sh hashes
```
**期待される結果**：1回目の `hashes` は全員「SHA-256（塩なし）」（`start` はデータを消さないので古いまま）。`tryfail` の最後で alice が正しいパスワードでログインすると、2回目の `hashes` では **alice だけ Argon2id に置き換わる**（bob・admin は次にログインするまで古いまま）。実際のサービスでは、このように「ログインできた時に置き換える」方法がよく使われます。

> 以降の `start` で `FIXES` を外すと、挙動は弱い版に戻りますが、**DB に入った Argon2id はそのまま**です。塩なし SHA-256 の状態に戻したいときは `reset` を使います。

---

# パート4：Cookie の属性を確かめる（約8分）
パート3のあと、保存の形はそのままで、設定を既定（弱い版）に戻して確かめます（`FIXES` なしの `start`。DB は消えません）。
```bash
./labctl.sh start
./labctl.sh cookie
```
**期待される結果**：HTTP（8871）も HTTPS（8872）も `Set-Cookie: session=…; Path=/` だけで、**HttpOnly・Secure・SameSite が付いていない**（この lab は教材用に、わざと外してあります。現実のフレームワークでは HttpOnly が既定で付くことがあります）。

## 4-1 直した版（FIXES=cookie）
```bash
FIXES=cookie ./labctl.sh start
./labctl.sh cookie
```
**期待される結果**：HTTP は `session=…; HttpOnly; Path=/; SameSite=Lax`。HTTPS は `session=…; Secure; HttpOnly; Path=/; SameSite=Lax`（**Secure は HTTPS 側だけ**。HTTP に付けると、ブラウザや curl が HTTP の接続に Cookie を送らず、ログインが続かない場合があるため）。

> **SameSite の違い**：`Strict` は同じサイトからのリクエストだけに送る。`Lax` はそれに加えて、他サイトからのリンクのクリック（GET）でも送る（リンクで開いたときにログイン切れに見えにくい）。OWASP は Strict を優先、または Lax を**明示**することを勧めています。属性を付けない場合の扱いはブラウザや版で違うので、**明示するのが安全**です。
>
> **この lab の Cookie について**：`session=…` は Flask の「署名つき Cookie」で、ログインした人の ID が Cookie の中に入っており（改ざんすると無効になる）、サーバーは状態を覚えません。スライドで説明した「ランダムな ID ＋サーバー側で管理」とは別の方式です。そのため**ログイン時に ID を作り直す・サーバー側で無効にする機能はなく**、ログアウトしても古い Cookie は使えてしまいます。署名の鍵が漏れると偽造もできます（第7・8回で扱います）。

## 4-2 ブラウザで JavaScript から Cookie が読めるか（余裕があれば・約5分）
1. `FIXES` なしで `./labctl.sh start` し、`http://localhost:8871/login` を開いて alice でログイン
2. `F12` →「コンソール」に `document.cookie` と入力して Enter → `session=…` が**表示される**（HttpOnly がない）
3. `FIXES=cookie ./labctl.sh start` のあとログインし直して同じ操作 → **空**（読めない）

> ブラウザの表示は、種類や版で少し違います。ブラウザは Cookie の**ポート番号を区別しない**ので、8871 と 8872 の両方でログインすると目印が混ざることがあります。

---

# パート5：認証と認可の違いを、画面（結果）で確かめる（約10分）
## 5-1 認可が足りない状態（既定）
```bash
./labctl.sh start
./labctl.sh authz
```
**期待される結果**：
- 未ログインで `/admin` → **200**（ログインなしで管理画面が見える）
- alice で `/orders` → 200（自分の注文。これが普通）
- alice で `/orders?user_id=2` → **bob の注文（デスクライト）が見える**
- alice で `/admin` → **200**（一般ユーザーなのに管理画面）

alice は**認証**（ログイン）には成功していますが、**認可**（してよいか）の確認がないため、他人の情報や管理画面が見えてしまいます。

## 5-2 認可を直した版
```bash
FIXES=admin,idor ./labctl.sh start
./labctl.sh authz
```
**期待される結果**：未ログインの `/admin` → **302**（ログイン画面へ。まだ「誰か」が不明＝認証が要る）。alice の `/orders?user_id=2` → bob の注文は**見えない**（自分の注文だけ）。alice の `/admin` → **403**（誰かは分かったが、してはいけない＝認可で拒否）。admin の `/admin` → **200**。

> 「302（ログインへ）」は認証の話、「403（禁止）」は認可の話です。詳しい攻撃と対策（IDOR など）は**第7回**で扱います。

---

# 演習（必須：問1・問3・問4で約20分）
自分で考えてから、解答を見ましょう。問2・問5は余裕があれば（約10分）。

**問1（表・必須）**：次の表を埋める。「元に戻せる？」は ○／×／鍵があれば○。**当てはまらないときは「該当しない」でよい**。
| 方法 | 元に戻せる？ | 鍵が要る？ | 使いどころ（1つ） |
|---|---|---|---|
| Base64（エンコード） | ? | ? | ? |
| SHA-256（ハッシュ） | ? | ? | ? |
| AES（共通鍵暗号） | ? | ? | ? |
| Ed25519 の電子署名 | ? | ? | ? |

**問2（余裕があれば）：パスワード保存の評価**：次の5つの保存方法を、「良い／だめ（不十分でも可）」で判定し、理由を1行で書く。(ア) 平文 (イ) AES で暗号化して、鍵はアプリの設定に置く (ウ) 塩なし SHA-256 (エ) 塩つき SHA-256 を1回 (オ) 塩つき Argon2id

**問3（必須）：HTTPS の守備範囲**：次の6つのうち、HTTPS だけで防げるものに○、防げないものに×を付け、×は何で防ぐか一言で書く。(a) カフェの Wi-Fi での盗み見 (b) 通信途中での内容の書き換え (c) 本物そっくりの偽サイト（HTTPS 対応） (d) 検索欄から DB を操作される弱点 (e) DB が盗まれてパスワードの値が漏れる (f) 端末のウイルスが画面を盗み見る

**問4（必須）：認証か認可か**：次の4つは認証の問題か、認可の問題か。(1) パスワードを間違えてログインできない (2) alice が admin 専用ページを開けて 403 にならない (3) 確認コードを入力してログインする (4) ログインできたが、URL の番号を変えると他人の注文が見える

**問5（余裕があれば）：Cookie**：次の2つの場面で、どの属性が効くか。(a) XSS で埋め込まれた JavaScript が `document.cookie` を読もうとする (b) 利用者が HTTP のサイトに誤ってつないでしまい、通信が盗み見される。また、HTTPS 側で HttpOnly と Secure を付けても**残る危険**を1つ書く。

---

## 後片付け（必ず・約2分）
```bash
./labctl.sh stop
```
**期待される結果**：`seclab-tls` と `seclab-web` が停止（`docker ps -a` で `Exited (143)` と出るのは、停止の合図で終わった正常な状態）。`/tmp/sec3` を消し忘れたら `rm -rf /tmp/sec3`。

## 出典（確認日 2026-12-29）
- OWASP Password Storage Cheat Sheet（Argon2id：19 MiB・反復2・並列1 ほか同等の組み合わせ、scrypt：N=2^17・r=8・p=1、bcrypt：作業係数10以上・72バイト）
- NIST SP 800-63B-4（2025年版）：パスワードの長さ・組み合わせ規則・定期変更・ブロックリスト・フィッシング耐性（米国政府向けの基準。広く参考にされる）
- OWASP Session Management Cheat Sheet、MDN「Set-Cookie」：Cookie の属性
- CRYPTREC 暗号リスト LS-0001-2026（令和8年12月25日）：表1で AES・SHA-256・GCM・CBC は電子政府推奨暗号、SHA-1 は運用監視暗号であること
- IPA／CRYPTREC「TLS 暗号設定ガイドライン」Ver.3.1.1（2025年4月）：この教材は「推奨セキュリティ型」4.1節を参考にしています。ほかの型・暗号スイートの章は、公式ページで確かめてください
- FIDO Alliance「Passkeys」
