#!/bin/sh
# CI の「関所」の例：3つの点検を順に行い、1つでも指摘があれば失敗（終了コード 1）にする。使い方: gate.sh before|after
d=/work/sample/$1
[ -d "$d" ] || { echo "使い方: gate.sh before|after"; exit 2; }
ng=0
echo "[1/3] 静的診断（Bandit・重大度が中以上）"
bandit -q -r "$d" -ll >/dev/null 2>&1 && echo "  → 合格" || { echo "  → 指摘あり"; ng=1; }
echo "[2/3] 秘密情報の検査（detect-secrets）"
n=$(detect-secrets scan --all-files "$d" | python -c 'import json,sys; print(sum(len(v) for v in json.load(sys.stdin)["results"].values()))')
[ "$n" = 0 ] && echo "  → 合格" || { echo "  → 指摘あり（$n 件）"; ng=1; }
echo "[3/3] 部品の点検（pip-audit・インターネットへ問い合わせる）"
pip-audit -r "$d/requirements.txt" --no-deps --disable-pip >/dev/null 2>&1 && echo "  → 合格" || { echo "  → 指摘あり（または問い合わせ失敗）"; ng=1; }
[ "$ng" = 0 ] && echo "結果：合格（CI は成功）" || echo "結果：不合格（CI は失敗して、ここで止まる）"
exit $ng
