#!/usr/bin/env python3
"""試しのリポジトリ用の、署名つきの目録を作る（SPEC_131 18.2 節の最初の確かめ。本番の鍵は使わない）。

使い方:
  python3 tools/notify/sandbox_manifest.py newkey <鍵のファイル>              # 試しの鍵を作る（鍵のファイルは git に入れない）
  python3 tools/notify/sandbox_manifest.py keys <鍵のファイル> <keys_sandbox.json>  # 公開鍵の表（NOTIFY_KEYS_FILE の中身）
  python3 tools/notify/sandbox_manifest.py sign <鍵のファイル> <出力の manifest.json> --serial N --packs p010,p011 [--lang en]

`sign` は、毎日の話の集（`daily: true`・話は 1 つ・題は「<番号>話 12/<日>」）を並べた目録に署名して書く。
アプリの検査（`ManifestPack.tryParse`）に通る形だけを作る。本番の目録の代わりには使わない。
"""

import argparse
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

KEY_ID = "sbx1"


def _load(path: Path) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(base64.b64decode(path.read_text().strip(), validate=True))


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("newkey")
    n.add_argument("key")
    k = sub.add_parser("keys")
    k.add_argument("key")
    k.add_argument("out")
    s = sub.add_parser("sign")
    s.add_argument("key")
    s.add_argument("out")
    s.add_argument("--serial", type=int, required=True)
    s.add_argument("--packs", required=True)
    s.add_argument("--lang", default="ja", choices=["ja", "en"])
    a = ap.parse_args()
    if a.cmd == "newkey":
        p = Path(a.key)
        if p.exists():
            print("鍵のファイルがすでにあります。上書きしません", file=sys.stderr)
            return 1
        raw = Ed25519PrivateKey.generate().private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
        p.write_text(base64.b64encode(raw).decode() + "\n")
        p.chmod(0o600)
        print(f"wrote {p}（git に入れない）")
        return 0
    priv = _load(Path(a.key))
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    if a.cmd == "keys":
        Path(a.out).write_text(json.dumps({KEY_ID: base64.b64encode(pub).decode()}, indent=2) + "\n")
        print(f"wrote {a.out}")
        return 0
    packs = []
    for i, pid in enumerate(x for x in a.packs.split(",") if x):
        num = int(pid[1:])
        packs.append({
            "id": pid, "revision": 1, "title": f"{num + 140}話 12/{(num % 28) + 1}", "order": 2 + i, "minAppBuild": 1,
            "storyIds": [f"s{num + 140}"], "daily": True, "day": "2026-12-17", "totalBytes": 1000,
            "index": {"path": f"packs/{pid}/r1/index.json", "bytes": 10, "sha256": "0" * 64},
        })
    body = {"app": "kowakaru", "serial": a.serial, "enabled": True, "packs": packs}
    if a.lang != "ja":
        body["lang"] = a.lang
    payload = json.dumps(body, ensure_ascii=False).encode()
    env = {"format": 1, "keyId": KEY_ID, "payload": base64.b64encode(payload).decode(), "signature": base64.b64encode(priv.sign(payload)).decode()}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(env) + "\n")
    print(f"wrote {out}（serial {a.serial}・{len(packs)} 集）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
