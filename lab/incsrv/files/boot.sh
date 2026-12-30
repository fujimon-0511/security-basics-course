#!/bin/bash
# 起動：作業用の領域（メモリ上の /work）を空にして用意する。起動のたびに同じ初期状態になる
set -e
mkdir -p /work/state
touch /work/ready
exec sleep infinity
