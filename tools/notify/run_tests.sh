#!/usr/bin/env bash
# 送る道具の試験（T-NF。SPEC_131 1.12 節）。標準ライブラリ＋cryptography。ワークフローの検査は PyYAML があれば行う。
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover -s tests -v
