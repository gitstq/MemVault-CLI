"""
命令行入口 — CLI Entry Point
MemVault-CLI 命令行接口
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import List, Optional

from . import __version__
from .config import Config
from .memory_store import MemoryStore
from .indexer import HybridSearchEngine
from .collector import ContextCollector
from .tui import Dashboard


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="memvault",
        description="🧠 MemVault-CLI — 轻量级终端AI上下文记忆引擎\n"
                    "   Lightweight Terminal AI Context Memory Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  memvault init                          初始化配置
  memvault collect ./my-project          采集项目上下文
  memvault collect ./my-project -a cursor  指定代理采集
  memvault search "database connection"  搜索记忆
  memvault search "auth" -p my_project   在指定项目中搜索
  memvault list                          列出所有项目
  memvault memories my_project_id        查看项目记忆
  memvault show 42                       查看记忆详情
  memvault index --rebuild               重建搜索索引
  memvault stats                         查看统计信息
  memvault export --format json          导出所有记忆
  memvault cleanup                       清理过期记忆
        """,
    )

    parser.add_argument("-v", "--version", action="version",
                        version=f"MemVault-CLI v{__version__}")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # init
    init_parser = subparsers.add_parser("init", help="初始化配置")
    init_parser.add_argument("--db-path", type=str, default=None,
                             help="自定义数据库路径")

    # collect
    collect_parser = subparsers.add_parser("collect", help="采集项目上下文")
    collect_parser.add_argument("path", type=str, help="项目路径")
    collect_parser.add_argument("-a", "--agent", type=str, default="generic",
                                help="AI代理类型 (默认: generic)")
    collect_parser.add_argument("--watch", action="store_true",
                                help="持续监控模式")

    # search
    search_parser = subparsers.add_parser("search", help="搜索记忆")
    search_parser.add_argument("query", type=str, help="搜索关键词")
    search_parser.add_argument("-p", "--project", type=str, default=None,
                               help="限定项目ID")
    search_parser.add_argument("-l", "--limit", type=int, default=10,
                               help="结果数量 (默认: 10)")
    search_parser.add_argument("--json", action="store_true",
                               help="JSON格式输出")

    # list
    list_parser = subparsers.add_parser("list", help="列出所有项目")
    list_parser.add_argument("-a", "--agent", type=str, default=None,
                             help="按代理筛选")

    # memories
    memories_parser = subparsers.add_parser("memories", help="查看项目记忆")
    memories_parser.add_argument("project_id", type=str, help="项目ID")
    memories_parser.add_argument("-c", "--category", type=str, default=None,
                                 help="按分类筛选")
    memories_parser.add_argument("-l", "--limit", type=int, default=20,
                                 help="显示数量 (默认: 20)")

    # show
    show_parser = subparsers.add_parser("show", help="查看记忆详情")
    show_parser.add_argument("memory_id", type=int, help="记忆ID")

    # index
    index_parser = subparsers.add_parser("index", help="管理搜索索引")
    index_parser.add_argument("--rebuild", action="store_true",
                              help="重建所有索引")
    index_parser.add_argument("-p", "--project", type=str, default=None,
                              help="限定项目")

    # stats
    subparsers.add_parser("stats", help="查看统计信息")

    # agents
    subparsers.add_parser("agents", help="查看代理配置")

    # add
    add_parser = subparsers.add_parser("add", help="手动添加记忆")
    add_parser.add_argument("-p", "--project", type=str, required=True,
                            help="项目ID")
    add_parser.add_argument("-t", "--title", type=str, default="",
                            help="标题")
    add_parser.add_argument("-c", "--content", type=str, required=True,
                            help="内容")
    add_parser.add_argument("--category", type=str, default="general",
                            help="分类")
    add_parser.add_argument("--tags", type=str, default="",
                            help="标签 (逗号分隔)")
    add_parser.add_argument("--importance", type=float, default=0.5,
                            help="重要性 (0.0-1.0)")

    # delete
    delete_parser = subparsers.add_parser("delete", help="删除记忆")
    delete_parser.add_argument("memory_id", type=int, help="记忆ID")
    delete_parser.add_argument("--confirm", action="store_true",
                               help="跳过确认")

    # export
    export_parser = subparsers.add_parser("export", help="导出记忆")
    export_parser.add_argument("-f", "--format", type=str, default="json",
                               choices=["json", "markdown"],
                               help="导出格式 (默认: json)")
    export_parser.add_argument("-p", "--project", type=str, default=None,
                               help="限定项目")
    export_parser.add_argument("-o", "--output", type=str, default=None,
                               help="输出文件路径")

    # cleanup
    subparsers.add_parser("cleanup", help="清理过期记忆")

    # config
    config_parser = subparsers.add_parser("config", help="管理配置")
    config_parser.add_argument("--get", type=str, default=None,
                               help="获取配置值")
    config_parser.add_argument("--set", type=str, nargs=2, metavar=("KEY", "VALUE"),
                               help="设置配置值")
    config_parser.add_argument("--show", action="store_true",
                               help="显示完整配置")

    return parser


def cmd_init(args: argparse.Namespace) -> int:
    """初始化命令"""
    config = Config()

    if args.db_path:
        config.set("db_path", str(Path(args.db_path).resolve()))

    config.ensure_dirs()
    config.save()

    # 初始化数据库
    store = MemoryStore(str(config.db_path))
    store.close()

    print(f"✅ MemVault-CLI 初始化完成!")
    print(f"   📁 配置目录: {config.config_path.parent}")
    print(f"   🗄️  数据库:   {config.db_path}")
    print(f"   📄 配置文件: {config.config_path}")
    return 0


def cmd_collect(args: argparse.Namespace) -> int:
    """采集命令"""
    config = Config()
    config.ensure_dirs()
    store = MemoryStore(str(config.db_path))
    collector = ContextCollector(config, store)

    try:
        if args.watch:
            print(f"👁️  持续监控模式: {args.path} (代理: {args.agent})")
            print(f"   按 Ctrl+C 停止\n")
            collector.watch_and_collect(args.path, args.agent)
        else:
            print(f"🔍 正在采集: {args.path} (代理: {args.agent})...")
            stats = collector.collect_project(args.path, args.agent)

            if "error" in stats:
                print(f"❌ 错误: {stats['error']}")
                return 1

            print(f"\n✅ 采集完成!")
            print(f"   📁 项目: {stats.get('project_name', 'N/A')}")
            print(f"   📊 扫描文件: {stats.get('total_files_scanned', 0)}")
            print(f"   🧠 新增记忆: {stats.get('total_memories_added', 0)}")
            print(f"   ⏭️  跳过文件: {stats.get('total_skipped', 0)}")

            if stats.get("categories"):
                print(f"\n   📁 分类明细:")
                for cat, count in stats["categories"].items():
                    print(f"      • {cat}: {count}")

            if stats.get("errors"):
                print(f"\n   ⚠️  错误 ({len(stats['errors'])}):")
                for err in stats["errors"][:5]:
                    print(f"      • {err}")

            # 自动重建索引
            engine = HybridSearchEngine(store)
            indexed = engine.index_all(stats.get("project_id"))
            print(f"\n   🔤 索引更新: {indexed} 条记忆已索引")

    except KeyboardInterrupt:
        print(f"\n\n⏹️  监控已停止")
    finally:
        store.close()

    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """搜索命令"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)

    results = engine.search(args.query, limit=args.limit,
                            project_id=args.project)

    if args.json:
        # 清理输出，移除不可序列化的内容
        output = []
        for r in results:
            item = {k: v for k, v in r.items() if k != "content"}
            item["content_preview"] = r.get("content", "")[:200]
            output.append(item)
        print(json.dumps(output, indent=2, ensure_ascii=False, default=str))
    else:
        dashboard = Dashboard(config, store, engine)
        dashboard.show_search_results(args.query, results, args.project)

    store.close()
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """列出项目"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)
    dashboard = Dashboard(config, store, engine)
    dashboard.show_projects()
    store.close()
    return 0


def cmd_memories(args: argparse.Namespace) -> int:
    """查看项目记忆"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)
    dashboard = Dashboard(config, store, engine)
    dashboard.show_project_memories(args.project_id, args.category, args.limit)
    store.close()
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    """查看记忆详情"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)
    dashboard = Dashboard(config, store, engine)
    dashboard.show_memory_detail(args.memory_id)
    store.close()
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    """索引管理"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)

    if args.rebuild:
        print("🔄 正在重建搜索索引...")
        start = time.time()
        count = engine.index_all(args.project)
        elapsed = time.time() - start
        print(f"✅ 索引重建完成: {count} 条记忆已索引 ({elapsed:.2f}s)")
    else:
        print("使用 --rebuild 重建索引")

    store.close()
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """统计信息"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)
    dashboard = Dashboard(config, store, engine)
    dashboard.show_overview()
    store.close()
    return 0


def cmd_agents(args: argparse.Namespace) -> int:
    """代理配置"""
    config = Config()
    store = MemoryStore(str(config.db_path))
    engine = HybridSearchEngine(store)
    dashboard = Dashboard(config, store, engine)
    dashboard.show_agents()
    store.close()
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    """手动添加记忆"""
    config = Config()
    store = MemoryStore(str(config.db_path))

    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []

    memory_id = store.add_memory(
        project_id=args.project,
        content=args.content,
        title=args.title,
        category=args.category,
        tags=tags,
        importance=args.importance,
    )

    # 更新索引
    engine = HybridSearchEngine(store)
    engine.index_memory(memory_id, args.content)

    print(f"✅ 记忆已添加: ID={memory_id}")
    store.close()
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """删除记忆"""
    config = Config()
    store = MemoryStore(str(config.db_path))

    if not args.confirm:
        memory = store.get_memory(args.memory_id)
        if memory:
            print(f"⚠️  确定要删除记忆 #{args.memory_id} \"{memory.get('title', '')}\"?")
            confirm = input("   输入 'yes' 确认: ").strip().lower()
            if confirm != "yes":
                print("   已取消")
                store.close()
                return 0

    success = store.delete_memory(args.memory_id)
    if success:
        print(f"✅ 记忆 #{args.memory_id} 已删除")
    else:
        print(f"❌ 删除失败: 记忆 #{args.memory_id} 不存在")

    store.close()
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    """导出记忆"""
    config = Config()
    store = MemoryStore(str(config.db_path))

    memories = store.search_memories(
        project_id=args.project,
        limit=100000,
    )

    if not memories:
        print("⚠️  没有可导出的记忆")
        store.close()
        return 1

    if args.format == "json":
        output = json.dumps(memories, indent=2, ensure_ascii=False, default=str)
    else:
        lines = ["# MemVault Export\n"]
        for m in memories:
            lines.append(f"## {m.get('title', 'Untitled')}\n")
            lines.append(f"- **ID**: {m['id']}")
            lines.append(f"- **分类**: {m.get('category', '')}")
            lines.append(f"- **标签**: {', '.join(m.get('tags', []))}")
            lines.append(f"- **来源**: {m.get('source_file', '')}")
            lines.append(f"- **重要性**: {m.get('importance', 0)}")
            lines.append(f"\n```\n{m.get('content', '')}\n```\n")
        output = "\n".join(lines)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"✅ 已导出 {len(memories)} 条记忆到: {args.output}")
    else:
        print(output)

    store.close()
    return 0


def cmd_cleanup(args: argparse.Namespace) -> int:
    """清理过期记忆"""
    config = Config()
    store = MemoryStore(str(config.db_path))

    count = store.cleanup_expired()
    if count > 0:
        print(f"🧹 已清理 {count} 条过期记忆")
        # 重建索引
        engine = HybridSearchEngine(store)
        engine.index_all()
        print("🔄 索引已更新")
    else:
        print("✨ 没有过期记忆需要清理")

    store.close()
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    """配置管理"""
    config = Config()

    if args.show:
        import pprint
        pprint.pprint(config._config)
    elif args.get:
        value = config.get(args.get)
        print(f"{args.get} = {value}")
    elif args.set:
        key, value = args.set
        # 尝试解析为数字或布尔值
        if value.lower() == "true":
            value = True
        elif value.lower() == "false":
            value = False
        else:
            try:
                value = int(value)
            except ValueError:
                try:
                    value = float(value)
                except ValueError:
                    pass
        config.set(key, value)
        config.save()
        print(f"✅ {key} = {value}")
    else:
        print("使用 --show 显示配置, --get KEY 获取值, --set KEY VALUE 设置值")

    return 0


# ==================== 命令路由 ====================

COMMAND_MAP = {
    "init": cmd_init,
    "collect": cmd_collect,
    "search": cmd_search,
    "list": cmd_list,
    "memories": cmd_memories,
    "show": cmd_show,
    "index": cmd_index,
    "stats": cmd_stats,
    "agents": cmd_agents,
    "add": cmd_add,
    "delete": cmd_delete,
    "export": cmd_export,
    "cleanup": cmd_cleanup,
    "config": cmd_config,
}


def main(argv: Optional[List[str]] = None) -> int:
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    handler = COMMAND_MAP.get(args.command)
    if handler:
        try:
            return handler(args)
        except Exception as e:
            print(f"\n❌ 错误: {e}", file=sys.stderr)
            return 1
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
