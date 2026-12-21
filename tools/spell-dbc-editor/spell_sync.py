# -*- coding: utf-8 -*-
r"""
spell_sync.py —— 命令行版（逻辑在 spell_dbc_core.py，GUI 用的是同一套）

用法：
  python spell_sync.py --schema-check                # 只检查 spell_template 结构与内置 DB_FIELDS 是否兼容
  python spell_sync.py --check                       # 从 MySQL 读 spell_template 并对比 Spell.dbc
  python spell_sync.py --check --id 20154
  python spell_sync.py --sync                        # 回写 Spell.dbc（自动备份）并打包 MPQ
  python spell_sync.py --sync --id 20154
  python spell_sync.py --sync --add 50000:十字军打击   # 顺便新增一条 DB 有/DBC 无的技能
  python spell_sync.py --tsv tools/spell_template.tsv --check   # 离线 TSV 模式
  参数：--host --port --user --password --database --dbc --dbc-dir --client --patch
"""
import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import spell_dbc_core as core  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tsv", default=None, help="离线 TSV（不给则连 MySQL）")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", default="3306")
    ap.add_argument("--user", default="mangos")
    ap.add_argument("--password", default="mangos")
    ap.add_argument("--database", default="classicmangos")
    ap.add_argument("--client", default=r"F:\wow112",
                    help="客户端目录（Data 输出与 dbc_backup 所在目录）")
    ap.add_argument("--dbc-dir", default=None,
                    help="Spell.dbc 所在目录（默认 <client>\\dbc；也可用 --dbc 指定完整文件）")
    ap.add_argument("--dbc", default=None, help="Spell.dbc 完整路径（优先于 --dbc-dir）")
    ap.add_argument("--patch", default="patch-3.MPQ")
    ap.add_argument("--id", type=int, default=None)
    ap.add_argument("--add", action="append", default=[], metavar="ID:中文名")
    ap.add_argument("--schema-check", action="store_true",
                    help="只检查 spell_template 列结构与内置 DB_FIELDS 是否兼容")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--top", type=int, default=25)
    args = ap.parse_args()

    if args.schema_check:
        rep = core.check_schema(args.host, args.port, args.user, args.password, args.database)
        print("spell_template 结构校验：%s（内置声明 %d 列，数据库实际 %d 列）"
              % ("通过" if rep["ok"] else "不通过", rep["spec_count"], rep["db_count"]))
        detail = core.format_schema_report(rep)
        if detail:
            print(detail)
        if not rep["ok"]:
            print("\n请对照服务端 src/game/Server/SQLStorages.cpp 的 SpellEntryfmt 更新 "
                  "tools/dbc/spell_dbc_core.py 顶部的 DB_FIELDS（见 README）。")
        return 0 if rep["ok"] else 2

    dbc_dir = args.dbc_dir or os.path.join(args.client, "dbc")
    dbc_path = args.dbc or os.path.join(dbc_dir, "Spell.dbc")
    rows = core.parse_tsv(args.tsv) if args.tsv else core.fetch_rows_from_db(
        args.host, args.port, args.user, args.password, args.database)
    dbc = core.SpellDbc(dbc_path)
    print("DB rows=%d  DBC records=%d  (%s)" % (len(rows), dbc.records, dbc_path))

    if args.check or not args.sync:
        diffs, missing_in_dbc, missing_in_db = core.compare(dbc, rows, args.id)
        print("有数值差异的技能: %d" % len(diffs))
        print("DB 有、DBC 没有: %d 条 %s" % (
            len(missing_in_dbc), missing_in_dbc[:20] if missing_in_dbc else ""))
        print("DBC 有、DB 没有: %d 条 %s" % (len(missing_in_db), missing_in_db[:20]))
        shown = 0
        for sid in sorted(diffs):
            if shown >= args.top and not args.id:
                print("... 其余 %d 条省略" % (len(diffs) - shown))
                break
            items = diffs[sid]
            print("  id %d: %d 个字段" % (sid, len(items)))
            for col, fld, want, got in items[:12]:
                print("     %-28s (col%-3d -> dbc[%3d])  DB=%s  DBC=%s"
                      % (core.COL_NAMES[col], col, fld, want, got))
            if len(items) > 12:
                print("     ... 还有 %d 个字段" % (len(items) - 12))
            shown += 1
        return 0

    # --sync
    client_dir = args.client
    backup = os.path.join(client_dir, "dbc_backup",
                          "Spell_%s.dbc" % time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    shutil.copy2(dbc_path, backup)
    print("已备份 -> %s" % backup)

    updated, fields, skipped = core.apply_sync(dbc, rows, args.id)
    print("数值同步：%d 个技能 / %d 个字段（跳过 DBC 中不存在的 %d 条）" % (updated, fields, skipped))

    added = []
    for spec in args.add:
        sid_s, _, zh = spec.partition(":")
        sid = int(sid_s)
        if sid not in rows:
            print("跳过新增 %d：DB 里没有这一行" % sid)
            continue
        if dbc.find(sid) >= 0:
            print("跳过新增 %d：DBC 里已存在" % sid)
            continue
        dbc.add_record_from_row(rows[sid], zh_name=zh.strip() or None, en_name=rows[sid][119])
        added.append(sid)
        print("新增技能 %d：%s -> %s" % (sid, rows[sid][119], zh.strip() or rows[sid][119]))
    dbc.save()
    print("已写入 %s（records=%d）" % (dbc_path, dbc.records))

    out_path = os.path.join(client_dir, "Data", args.patch)
    count, size = core.pack_patch(dbc_dir, out_path)
    print("已打包 %s：%d 个文件，%.1f MB" % (out_path, count, size / 1048576.0))
    records, fields_n, recsize, found = core.verify_patch(out_path, added)
    print("回读校验：records=%d fields=%d recsize=%d %s" % (records, fields_n, recsize, found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
