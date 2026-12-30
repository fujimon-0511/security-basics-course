#!/bin/bash
# 起動：作業用の領域（メモリ上の /work）に、設定と1週間分の架空ログを作る。起動のたびに同じ内容になる
set -e
W=/work
mkdir -p $W/etc $W/logs $W/data $W/alerts $W/chain
python3 /opt/monlab/mon.py init
touch $W/ready
exec sleep infinity
