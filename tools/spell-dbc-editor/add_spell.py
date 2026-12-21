# -*- coding: utf-8 -*-
r"""
add_spell.py —— 往客户端 Spell.dbc 里克隆一条新技能记录（1.12.1 / build 5875）

用法：
  python add_spell.py --src 20424 --id 50000 --name-zh 十字军打击 --name-en "Crusader Strike"
  参数：--dbc <path> 默认 F:\wow112\dbc\Spell.dbc

做的事：
  1. 复制 --src 的 692 字节记录；
  2. 把 Id(字段0) 改成 --id；
  3. 往字符串块末尾追加新字符串，把 zhCN 名(字段124) 和 enUS 名(字段120) 指过去；
     其余字符串（Rank / Description / ToolTip）沿用原记录的偏移，不重复存；
  4. 按 Id 升序插入（不满足升序会直接报错退出）；
  5. 原文件只备份一次 .bak_add。
"""
import argparse
import os
import shutil
import struct
import sys

DBC_FIELDS = 173
DBC_RECSIZE = 692
F_ID = 0
F_NAME_EN = 120     # SpellName slot0 (enUS)
F_NAME_ZH = 124     # SpellName slot4 (zhCN)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dbc", default=r"F:\wow112\dbc\Spell.dbc")
    ap.add_argument("--src", type=int, required=True)
    ap.add_argument("--id", type=int, required=True)
    ap.add_argument("--name-zh", default=None)
    ap.add_argument("--name-en", default=None)
    args = ap.parse_args()

    with open(args.dbc, "rb") as f:
        magic, records, fields, recsize, strsize = struct.unpack("<4sIIII", f.read(20))
        if magic != b"WDBC" or fields != DBC_FIELDS or recsize != DBC_RECSIZE:
            raise SystemExit("unexpected Spell.dbc layout: %r %d %d" % (magic, fields, recsize))
        data = bytearray(f.read(records * recsize))
        sblock = bytearray(f.read(strsize))

    ids = [struct.unpack_from("<i", data, i * recsize)[0] for i in range(records)]
    if not all(ids[i] < ids[i + 1] for i in range(len(ids) - 1)):
        raise SystemExit("Spell.dbc is not sorted by Id, abort")

    def find(sid):
        lo, hi = 0, records - 1
        while lo <= hi:
            m = (lo + hi) // 2
            if ids[m] == sid:
                return m
            if ids[m] < sid:
                lo = m + 1
            else:
                hi = m - 1
        return -1

    if find(args.id) >= 0:
        raise SystemExit("id %d already exists in Spell.dbc" % args.id)
    src_idx = find(args.src)
    if src_idx < 0:
        raise SystemExit("source spell %d not found in Spell.dbc" % args.src)

    rec = bytearray(data[src_idx * recsize:(src_idx + 1) * recsize])

    def add_string(text):
        if text is None:
            return None
        off = len(sblock)
        sblock.extend(text.encode("utf-8") + b"\x00")
        return off

    off_zh = add_string(args.name_zh)
    off_en = add_string(args.name_en)

    struct.pack_into("<i", rec, F_ID * 4, args.id)
    if off_zh is not None:
        struct.pack_into("<i", rec, F_NAME_ZH * 4, off_zh)
    if off_en is not None:
        struct.pack_into("<i", rec, F_NAME_EN * 4, off_en)

    # 按 Id 找插入位置（保持升序）
    pos = 0
    while pos < records and ids[pos] < args.id:
        pos += 1
    data[pos * recsize:pos * recsize] = rec
    records += 1

    backup = args.dbc + ".bak"
    if not os.path.exists(backup):
        shutil.copy2(args.dbc, backup)
        print("已备份原文件 -> %s" % backup)

    with open(args.dbc, "wb") as f:
        f.write(struct.pack("<4sIIII", b"WDBC", records, fields, recsize, len(sblock)))
        f.write(data)
        f.write(sblock)

    print("已添加 id=%d（克隆自 %d，插入位置 %d），records %d -> %d，strsize %d -> %d"
          % (args.id, args.src, pos, records - 1, records, strsize, len(sblock)))
    print("zhCN 名: %r  enUS 名: %r" % (args.name_zh, args.name_en))


if __name__ == "__main__":
    sys.exit(main())
