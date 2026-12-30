#!/bin/bash
# 起動：作業用の領域（メモリ上の /work）に、版 1.0 の小さなサービスと練習データを置く。起動のたびに同じ内容になる
set -e
python3 /opt/patlab/pat.py init
touch /work/ready
exec sleep infinity
