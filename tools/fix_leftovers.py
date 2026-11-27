# -*- coding: utf-8 -*-
"""兜底：把仍然残留「下载地址 / 下载密码」的书目 md 重写成干净版。"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_site as b

PAT = re.compile(r"tutu365|netlify|下载密码|download password")
ROOT = b.ROOT


def main():
    n = 0
    scanned = 0
    failed = 0
    for dirpath, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "_cache", "tools", "data", "assets", "resources", "node_modules")]
        for name in names:
            if not name.lower().endswith(".md"):
                continue
            p = os.path.join(dirpath, name)
            scanned += 1
            try:
                text = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            if not PAT.search(text):
                continue
            f = b.parse_stub(text)
            raw = f.get("name") or os.path.splitext(name)[0]
            nm, author, year, pub, fmt = b.split_name(raw)
            if not fmt:
                fmt = f.get("fmt", "")
            new = b.clean_md(nm, f.get("lang", ""), f.get("size", ""), fmt, f.get("md5", ""))
            try:
                open(p, "w", encoding="utf-8").write(new)
                n += 1
            except OSError as exc:
                failed += 1
                if failed <= 5:
                    print("FAIL", p, exc, flush=True)
    print("扫描 %d 个 md，清理残留 %d 个，失败 %d 个" % (scanned, n, failed), flush=True)


if __name__ == "__main__":
    main()
