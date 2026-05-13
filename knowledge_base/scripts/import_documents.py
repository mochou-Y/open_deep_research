#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量导入文档到知识库

支持从目录批量导入 txt、md、json 格式的文档。
"""
import sys
import io

# 设置标准输出编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import argparse
import json
import sqlite3
from pathlib import Path


# 配置
DB_PATH = Path(__file__).parent.parent / "knowledge.db"

# 支持的文件扩展名
SUPPORTED_EXTENSIONS = {'.txt', '.md', '.json'}


def get_db_connection():
    """获取数据库连接。"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def import_single_file(file_path: Path, category: str = "general", tags: list = None) -> dict:
    """导入单个文件到知识库。"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 根据文件扩展名处理
        if file_path.suffix == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

                # 支持单文档和批量文档
                if isinstance(data, list):
                    docs = data
                else:
                    docs = [data]

                for doc in docs:
                    title = doc.get('title', file_path.stem)
                    content = doc.get('content', doc.get('text', ''))
                    doc_category = doc.get('category', category)
                    doc_tags = json.dumps(doc.get('tags', tags or []))

                    if content:
                        cursor.execute("""
                            INSERT INTO documents (title, content, category, tags, source)
                            VALUES (?, ?, ?, ?, ?)
                        """, (title, content, doc_category, doc_tags, str(file_path)))

                imported_count = len(docs)

        else:
            # txt 或 md 文件
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            title = file_path.stem
            tags_json = json.dumps(tags or [])

            cursor.execute("""
                INSERT INTO documents (title, content, category, tags, source)
                VALUES (?, ?, ?, ?, ?)
            """, (title, content, category, tags_json, str(file_path)))

            imported_count = 1

        conn.commit()
        conn.close()

        return {
            "success": True,
            "file": str(file_path),
            "count": imported_count
        }

    except Exception as e:
        conn.close()
        return {
            "success": False,
            "file": str(file_path),
            "error": str(e)
        }


def import_directory(directory: Path, category: str = "general", tags: list = None,
                     recursive: bool = True, pattern: str = "*") -> dict:
    """批量导入目录下所有支持的文件。"""
    if not directory.exists():
        raise ValueError(f"目录不存在: {directory}")

    # 查找所有支持的文件
    if recursive:
        files = []
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(directory.rglob(f"*{ext}"))
    else:
        files = []
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(directory.glob(f"*{ext}"))

    print(f"找到 {len(files)} 个文件待导入\n")

    # 逐个导入
    results = {
        "total": len(files),
        "success": 0,
        "failed": 0,
        "details": []
    }

    for i, file_path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] 导入: {file_path.name} ... ", end="", flush=True)

        result = import_single_file(file_path, category, tags)

        if result["success"]:
            print(f"OK ({result['count']} docs)")
            results["success"] += 1
        else:
            print(f"FAIL ({result['error']})")
            results["failed"] += 1

        results["details"].append(result)

    return results


def list_files(directory: Path, recursive: bool = True) -> list:
    """列出目录下所有支持的文件。"""
    if not directory.exists():
        return []

    files = []
    if recursive:
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(directory.rglob(f"*{ext}"))
    else:
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(directory.glob(f"*{ext}"))

    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description="批量导入文档到知识库")
    parser.add_argument("--dir", "-d", type=Path, help="要导入的目录路径")
    parser.add_argument("--file", "-f", type=Path, help="要导入的单个文件路径")
    parser.add_argument("--category", "-c", default="general", help="默认分类")
    parser.add_argument("--tags", "-t", nargs="*", help="默认标签列表")
    parser.add_argument("--recursive", "-r", action="store_true", default=True,
                        help="递归扫描子目录")
    parser.add_argument("--list-only", "-l", action="store_true",
                        help="仅列出文件，不导入")
    parser.add_argument("--init", "-i", action="store_true",
                        help="先初始化数据库")

    args = parser.parse_args()

    # 初始化数据库
    if args.init or (not args.file and not args.dir):
        print("初始化数据库...")
        from init_knowledge_base import init_database
        init_database()
        print()

    # 检查参数
    if not args.file and not args.dir:
        # 默认导入 documents 目录
        docs_dir = Path(__file__).parent.parent / "documents"
        if docs_dir.exists():
            args.dir = docs_dir

    if not args.file and not args.dir:
        parser.print_help()
        return

    # 列出文件
    if args.list_only:
        if args.dir:
            files = list_files(args.dir, args.recursive)
            print(f"找到 {len(files)} 个文件:\n")
            for f in files:
                print(f"  - {f}")
        return

    # 导入文件
    if args.file:
        if not args.file.exists():
            print(f"错误: 文件不存在: {args.file}")
            return

        print(f"导入文件: {args.file}")
        result = import_single_file(args.file, args.category, args.tags)

        if result["success"]:
            print(f"OK: {result['count']} docs imported")
        else:
            print(f"FAIL: {result['error']}")

    elif args.dir:
        print(f"导入目录: {args.dir}")
        print(f"分类: {args.category}")
        print(f"标签: {args.tags or []}\n")

        results = import_directory(
            args.dir,
            args.category,
            args.tags,
            args.recursive
        )

        print("\n" + "=" * 50)
        print(f"导入完成！")
        print(f"  总计: {results['total']}")
        print(f"  成功: {results['success']}")
        print(f"  失败: {results['failed']}")


if __name__ == "__main__":
    main()