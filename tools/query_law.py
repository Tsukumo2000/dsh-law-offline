#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
query_law.py — 中国法律条文查询工具（离线）

数据来源：国家法律法规数据库（flk.npc.gov.cn）的官方条款树
重要说明：summary 字段是模型生成的要点，**不是法条原文**；引用原文请查官方。

用法：
  python query_law.py list                          # 库内有哪些法
  python query_law.py find <关键词>                  # 在条款路径/条号里搜
  python query_law.py search <关键词> [--limit 20]   # 全文检索（FTS）
  python query_law.py article <条号>                 # 按条号精确查，如 第四百六十四条
  python query_law.py chapter <法律名> <章节关键词>    # 列出某章的全部条款
  python query_law.py stats                          # 库统计
"""
import argparse
import json
import os
import sqlite3
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES = [
    os.path.join(_HERE, "..", "data", "law.db"),
    os.path.join(_HERE, "law.db"),
    os.path.join(_HERE, "data", "law.db"),
]
DB = next((os.path.normpath(p) for p in _CANDIDATES if os.path.exists(p)), None)


def die(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False))
    sys.exit(0)


def conn():
    if not DB or not os.path.exists(DB):
        die(f"数据库不存在: {DB}")
    return sqlite3.connect(DB)


def out(**kw):
    kw["source"] = "data/law.db"
    kw["disclaimer"] = "summary 为模型生成的要点，非法条原文；引用请查官方原文"
    print(json.dumps(kw, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--limit", type=int, default=20)
    a = ap.parse_args()

    c = conn()
    cur = c.cursor()

    if a.cmd == "list":
        rows = cur.execute("SELECT title, publish_date, effective_date, article_count FROM laws").fetchall()
        out(laws=[{"title": r[0], "publish": r[1], "effective": r[2], "articles": r[3]} for r in rows])

    elif a.cmd == "stats":
        n = cur.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        s = cur.execute("SELECT COUNT(*) FROM articles WHERE summary IS NOT NULL").fetchone()[0]
        out(total_articles=n, with_summary=s, without_summary=n - s)

    elif a.cmd == "article":
        if not a.args:
            die("用法: article <条号>")
        no = a.args[0]
        rows = cur.execute(
            "SELECT law, path, article_no, summary FROM articles WHERE article_no=?",
            (no,)).fetchall()
        if not rows:
            die(f"找不到条号「{no}」。格式如：第四百六十四条")
        out(matches=[{"law": r[0], "path": r[1], "article_no": r[2], "summary": r[3]} for r in rows])

    elif a.cmd in ("find", "search"):
        if not a.args:
            die(f"用法: {a.cmd} <关键词>")
        kw = a.args[0]
        like = f"%{kw}%"
        rows = cur.execute("""
            SELECT law, path, article_no, summary FROM articles
            WHERE article_no LIKE ? OR path LIKE ? OR summary LIKE ?
            LIMIT ?
        """, (like, like, like, a.limit)).fetchall()
        cnt = cur.execute("""
            SELECT COUNT(*) FROM articles
            WHERE article_no LIKE ? OR path LIKE ? OR summary LIKE ?
        """, (like, like, like)).fetchone()[0]
        out(keyword=kw, total=cnt, shown=len(rows),
            results=[{"law": r[0], "path": r[1], "article_no": r[2], "summary": r[3]} for r in rows])

    elif a.cmd == "chapter":
        if len(a.args) < 2:
            die("用法: chapter <法律名关键词> <章节关键词>")
        law, chap = a.args[0], a.args[1]
        rows = cur.execute("""
            SELECT law, path, article_no, summary FROM articles
            WHERE law LIKE ? AND path LIKE ?
            ORDER BY id LIMIT ?
        """, (f"%{law}%", f"%{chap}%", a.limit)).fetchall()
        if not rows:
            die(f"没找到：法={law} 章={chap}")
        out(law=rows[0][0], chapter=rows[0][1],
            count=len(rows),
            articles=[{"article_no": r[2], "summary": r[3]} for r in rows])

    else:
        die(f"未知命令: {a.cmd}。可用: list/find/search/article/chapter/stats")

    c.close()


if __name__ == "__main__":
    main()
