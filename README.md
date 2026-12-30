# 情報セキュリティ基礎講座

開発経験の浅いエンジニアが、**Webアプリを中心に、開発・運用・保守・非機能要件のどこでセキュリティが必要になるか**を理解し、基本的な攻撃と対策を自分の手で試せるようになるための講座です（全12回）。

各回は「① スライドで考え方を理解 → ② ハンズオンで練習アプリを触る → ③ 演習を解いて解答で確認」の3段構成です。

## 準備（最初に1回だけ）

| 必要なもの | 内容 |
|---|---|
| OS | Windows 11 + WSL2 + Ubuntu（Mac / Linux は Docker があれば OK） |
| Docker | WSL 内の Docker Engine または Docker Desktop。`docker compose version` が動くこと |
| 空き | メモリ 2GB、ディスク 2GB 程度（練習アプリは軽量） |
| 初回ビルド | 回線によって 2〜5 分 |
| ブラウザ | 練習アプリとスライドを見るために使う |
| 置き場所 | `git clone https://github.com/fujimon-0511/security-basics-course.git security-course` で、**`security-course` というフォルダ名で**好きな場所に置く。WSL では Windows の C ドライブは `/mnt/c/` の下に見える（例：`cd /mnt/c/Users/自分の名前/security-course/lab`。自分の置き場所に読み替える） |

> WSL は、スタートメニューで「Ubuntu」を開くと使えます。`pwd` で今の場所、`ls` で中身を確認できます（`lab` フォルダで `labctl.sh` が見えれば成功）。
> Docker Desktop の利用条件は規模などで変わります。Docker 公式のライセンス条件を確認してください。手順は Docker Compose v2（`docker compose`）を使います。

**目安の時間**（見積もりです。スライドは1回 約35〜40分。長い回は、スライドとハンズオンを2回に分けると楽です）

| 回 | 必須 | 余裕があれば |
|---|---|---|
| 1 | 約85分 | － |
| 2 | 約80分 | － |
| 3 | 約85分 | ＋約40分 |
| 4（机上演習） | 約87分 | ＋約30分 |
| 5（机上演習） | 約76分 | ＋約50分 |
| 6 | 約76分 | ＋約36分 |
| 7 | 約65分 | ＋約43分 |
| 8 | 約65分 | ＋約19分 |
| 9 | 約65分 | ＋約21分 |
| 10 | 約65分 | ＋約22分 |
| 11 | 約65分 | ＋約21分 |
| 12（総合演習） | 約70分 | ＋約20分 |

> 個人情報保護法の改正（令和8年）は 2027-01-17 から順に施行される予定です。それ以降は、第4回・第12回の内容を個人情報保護委員会の最新の案内とあわせて確かめてください。

## 教材一覧

| 回 | テーマ | スライド | ハンズオン | 状態 |
|---|---|---|---|---|
| 1 | 情報セキュリティとは（CIA・リスク・多層防御）＋練習アプリ | [slides/01-basics.html](slides/01-basics.html) | [handson/01-basics.md](handson/01-basics.md)（解答：[answers](handson/01-basics-answers.md)） | ✅ |
| 2 | 攻撃の手口と事故の事例 | [slides/02-attacks.html](slides/02-attacks.html) | [handson/02-attacks.md](handson/02-attacks.md)（解答：[answers](handson/02-attacks-answers.md)） | ✅ |
| 3 | 暗号・認証・セッション | [slides/03-crypto-auth.html](slides/03-crypto-auth.html) | [handson/03-crypto-auth.md](handson/03-crypto-auth.md)（解答：[answers](handson/03-crypto-auth-answers.md)） | ✅ |
| 4 | 【非機能】要件の決め方 | [slides/04-requirements.html](slides/04-requirements.html) | [handson/04-requirements.md](handson/04-requirements.md)（解答：[answers](handson/04-requirements-answers.md)） | ✅ |
| 5 | 【設計】脅威の洗い出し | [slides/05-design.html](slides/05-design.html) | [handson/05-design.md](handson/05-design.md)（解答：[answers](handson/05-design-answers.md)） | ✅ |
| 6 | 【開発】Webの脆弱性①（入力の扱い：SQL・XSS ほか） | [slides/06-web-injection.html](slides/06-web-injection.html) | [handson/06-web-injection.md](handson/06-web-injection.md)（解答：[answers](handson/06-web-injection-answers.md)） | ✅ |
| 7 | 【開発】Webの脆弱性②（認可の不備・CSRF・セッション管理、余裕があれば SSRF・アップロード・CORS） | [slides/07-web-session.html](slides/07-web-session.html) | [handson/07-web-session.md](handson/07-web-session.md)（解答：[answers](handson/07-web-session-answers.md)） | ✅ |
| 8 | 【開発】安全な開発の進め方（レビュー・静的/動的診断・部品の点検 SCA/SBOM・秘密情報・CI） | [slides/08-secure-dev.html](slides/08-secure-dev.html) | [handson/08-secure-dev.md](handson/08-secure-dev.md)（解答：[answers](handson/08-secure-dev-answers.md)） | ✅ |
| 9 | 【運用】サーバーとクラウドの守り方（要塞化・ファイアウォール・SSH の鍵・責任共有・IAM・公開設定のミス） | [slides/09-server-cloud.html](slides/09-server-cloud.html) | [handson/09-server-cloud.md](handson/09-server-cloud.md)（解答：[answers](handson/09-server-cloud-answers.md)） | ✅ |
| 10 | 【運用】ログと監視（何を残すか・残してはいけない情報・痕跡の見つけ方・通知のしきい値・時刻・保管） | [slides/10-logging.html](slides/10-logging.html) | [handson/10-logging.md](handson/10-logging.md)（解答：[answers](handson/10-logging-answers.md)） | ✅ |
| 11 | 【保守】脆弱性情報とパッチ適用（CVE・CVSS・KEV・JVN・優先度づけ・更新と切り戻し・回避策・サポート終了） | [slides/11-patching.html](slides/11-patching.html) | [handson/11-patching.md](handson/11-patching.md)（解答：[answers](handson/11-patching-answers.md)） | ✅ |
| 12 | 【保守】事故対応＋総合演習（流れ・最初の1時間・証拠保全・報告先・責めない振り返り・全12回のまとめ。まなびストアの架空の事故で、時系列→証拠→封じ込め→修正→復旧→報告書） | [slides/12-incident.html](slides/12-incident.html) | [handson/12-incident.md](handson/12-incident.md)（解答：[answers](handson/12-incident-answers.md)） | ✅ |

## スライドの使い方
- Web で見る：<https://fujimon-0511.github.io/security-basics-course/>（各回の「スライド」のリンクから開けます）
- HTML ファイルをダブルクリックするとブラウザで開きます
- `→` / `←` / スペースでページ送り、`F` で全画面、`Ctrl+P` →「PDFに保存」で PDF 化

## 練習アプリ（lab/）
架空の通販サイト「まなびストア」を WSL の Docker で動かします。**自分のPCからだけ**（`http://localhost:8871`、第3回で使う HTTPS は `https://localhost:8872`）アクセスできます。詳しくは [lab/README.md](lab/README.md)。

```bash
cd <置いた場所>/security-course/lab
./labctl.sh start    # 起動（初回は数分）
./labctl.sh check    # 動作確認
./labctl.sh reset    # 初期状態に戻す
./labctl.sh stop     # 停止（終わったら必ず）
```

## 練習の約束（必ず守ってください）
- 攻撃の練習は、**自分の練習アプリにだけ**行います。許可のない相手のサイトやサーバーに試すと、**不正アクセス禁止法**などに触れるおそれがあります
- 練習アプリには弱点をわざと入れています。**インターネットに公開しない**でください（手順どおり `127.0.0.1` 限定で動きます）
- 練習アプリの中のユーザー・パスワード・メールアドレスは、すべて架空のダミーです。本番では使わないでください

## 方針とライセンス
- 教材・スクリプトはすべて自作で、データは架空です。自己責任でご利用ください
- 事故事例・統計・法律・規格を扱う回では、出典と確認日を書きます
- 名称（Docker、Flask など）は各社・各団体の商標または登録商標です。この教材は各社と提携・承認を受けたものではありません
- ライセンス：
  - 文書（スライド・手順書・解答・README）：[CC BY 4.0](LICENSE)。作者名「情報セキュリティ基礎講座 作成者」と出典を表示すれば、自由に使えます
  - `lab/` のプログラム・設定ファイル：[MIT License](lab/LICENSE)
