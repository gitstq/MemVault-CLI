"""
终端交互式仪表盘 — TUI Dashboard
Terminal Interactive Dashboard
"""

import os
import sys
import time
from typing import Any, Dict, List, Optional

from .config import Config
from .memory_store import MemoryStore
from .indexer import HybridSearchEngine


# ==================== 颜色与样式 ====================

class Colors:
    """终端颜色工具"""

    # 前景色
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"

    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # 背景色
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"

    # 亮色
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    @classmethod
    def disable(cls) -> None:
        """禁用颜色（非TTY环境）"""
        for attr in dir(cls):
            if attr.startswith("_"):
                continue
            val = getattr(cls, attr)
            if isinstance(val, str) and val.startswith("\033"):
                setattr(cls, attr, "")


# 检测是否支持颜色
if not sys.stdout.isatty():
    Colors.disable()


# ==================== TUI 组件 ====================

def clear_screen() -> None:
    """清屏"""
    os.system("clear" if os.name != "nt" else "cls")


def print_header(title: str, width: int = 70) -> None:
    """打印标题栏"""
    padding = width - len(title) - 4
    left_pad = padding // 2
    right_pad = padding - left_pad
    print(f"\n{Colors.BRIGHT_CYAN}{Colors.BOLD}{'─' * width}{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}{Colors.BOLD}│{' ' * left_pad}{title}{' ' * right_pad}│{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}{Colors.BOLD}{'─' * width}{Colors.RESET}\n")


def print_section(title: str) -> None:
    """打印分区标题"""
    print(f"\n{Colors.BRIGHT_YELLOW}{Colors.BOLD}  ▸ {title}{Colors.RESET}")
    print(f"  {Colors.DIM}{'─' * 50}{Colors.RESET}")


def print_kv(key: str, value: str, indent: int = 4) -> None:
    """打印键值对"""
    print(f"{' ' * indent}{Colors.CYAN}{key}{Colors.RESET}: {value}")


def print_stat_card(label: str, value: str, color: str = Colors.BRIGHT_GREEN) -> None:
    """打印统计卡片"""
    print(f"  {Colors.BG_BLUE}{Colors.WHITE} {label:>16} {Colors.RESET} "
          f"{color}{Colors.BOLD}{value}{Colors.RESET}")


def print_memory_card(memory: Dict[str, Any], index: int,
                      show_content: bool = True, max_content_len: int = 200) -> None:
    """打印记忆卡片"""
    # 标题行
    score = memory.get("relevance_score", 0)
    score_str = f"{score:.2f}" if score else "—"
    importance = memory.get("importance", 0.5)

    # 重要性颜色
    if importance >= 0.8:
        imp_color = Colors.BRIGHT_RED
        imp_icon = "🔴"
    elif importance >= 0.6:
        imp_color = Colors.BRIGHT_YELLOW
        imp_icon = "🟡"
    else:
        imp_color = Colors.BRIGHT_GREEN
        imp_icon = "🟢"

    # 分类图标
    cat_icons = {
        "context": "📋", "config": "⚙️", "documentation": "📖",
        "source_code": "💻", "test": "🧪", "environment": "🔧",
        "api": "🌐", "database": "🗄️", "general": "📄",
    }
    cat_icon = cat_icons.get(memory.get("category", "general"), "📄")

    print(f"\n  {Colors.BOLD}{Colors.BRIGHT_WHITE}[{index + 1}]{Colors.RESET} "
          f"{cat_icon} {Colors.BRIGHT_CYAN}{memory.get('title', 'Untitled')}{Colors.RESET}")
    print(f"      {imp_icon} 重要性: {imp_color}{importance:.1f}{Colors.RESET}  "
          f"📊 相关度: {Colors.BRIGHT_GREEN}{score_str}{Colors.RESET}  "
          f"🏷️ 标签: {Colors.DIM}{', '.join(memory.get('tags', []))}{Colors.RESET}")

    if memory.get("source_file"):
        print(f"      📁 来源: {Colors.DIM}{memory['source_file']}{Colors.RESET}")

    # 内容预览
    if show_content:
        content = memory.get("content", "")
        if content:
            # 截断并清理
            preview = content[:max_content_len].replace("\n", " ").strip()
            if len(content) > max_content_len:
                preview += "..."
            print(f"      💬 {Colors.DIM}{preview}{Colors.RESET}")

    # 时间
    created = memory.get("created_at", 0)
    if created:
        time_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(created))
        print(f"      🕐 创建: {Colors.DIM}{time_str}{Colors.RESET}  "
              f"👁️ 访问: {memory.get('access_count', 0)}次")


def print_progress_bar(current: int, total: int, width: int = 30,
                       label: str = "") -> None:
    """打印进度条"""
    if total == 0:
        ratio = 1.0
    else:
        ratio = current / total

    filled = int(width * ratio)
    bar = "█" * filled + "░" * (width - filled)

    print(f"\r  {label} [{Colors.BRIGHT_GREEN}{bar}{Colors.RESET}] "
          f"{Colors.BOLD}{current}/{total}{Colors.RESET}", end="", flush=True)


# ==================== TUI 仪表盘 ====================

class Dashboard:
    """终端交互式仪表盘"""

    def __init__(self, config: Config, store: MemoryStore,
                 engine: HybridSearchEngine):
        self.config = config
        self.store = store
        self.engine = engine
        self._running = False

    def show_overview(self) -> None:
        """显示总览仪表盘"""
        clear_screen()
        print_header("🧠 MemVault-CLI — AI上下文记忆引擎", 70)

        stats = self.store.get_stats()

        # 统计卡片
        print_section("📊 存储概览")
        print_stat_card("💾 总记忆数", str(stats["total_memories"]))
        print_stat_card("📂 项目数", str(stats["total_projects"]))
        print_stat_card("🔤 索引词数", str(stats["total_indexed_terms"]))
        print_stat_card("📦 数据库大小", stats["db_size_human"])

        # 分类统计
        if stats.get("categories"):
            print_section("📁 分类统计")
            for cat, count in list(stats["categories"].items())[:8]:
                bar_len = min(int(count / max(stats["categories"].values()) * 20), 20)
                bar = "█" * bar_len
                print(f"    {Colors.CYAN}{cat:<16}{Colors.RESET} "
                      f"{Colors.BRIGHT_GREEN}{bar}{Colors.RESET} {count}")

        # 代理统计
        if stats.get("agents"):
            print_section("🤖 代理统计")
            for agent, count in list(stats["agents"].items())[:6]:
                print(f"    {Colors.MAGENTA}{agent:<16}{Colors.RESET} "
                      f"{Colors.BRIGHT_CYAN}{count}{Colors.RESET} 条记忆")

        # 活跃代理
        print_section("⚡ 活跃代理")
        for agent_info in self.config.list_agents():
            status = f"{Colors.BRIGHT_GREEN}✓ 已启用{Colors.RESET}" if agent_info["enabled"] \
                else f"{Colors.DIM}✗ 未启用{Colors.RESET}"
            print(f"    {Colors.WHITE}{agent_info['display_name']:<20}{Colors.RESET} {status}")

        print(f"\n{Colors.DIM}{'─' * 70}{Colors.RESET}")
        print(f"  {Colors.DIM}v{self.config.get('version', '1.0.0')} | "
              f"数据库: {self.store.db_path}{Colors.RESET}\n")

    def show_projects(self) -> None:
        """显示项目列表"""
        clear_screen()
        print_header("📂 项目列表", 70)

        projects = self.store.list_projects()
        if not projects:
            print(f"\n  {Colors.YELLOW}⚠️  暂无项目，使用 'memvault collect <path>' 添加项目{Colors.RESET}\n")
            return

        for i, proj in enumerate(projects):
            updated = time.strftime("%Y-%m-%d %H:%M",
                                    time.localtime(proj.get("updated_at", 0)))
            print(f"\n  {Colors.BOLD}{Colors.BRIGHT_WHITE}[{i + 1}]{Colors.RESET} "
                  f"📁 {Colors.BRIGHT_CYAN}{proj['name']}{Colors.RESET}")
            print(f"      🤖 代理: {Colors.MAGENTA}{proj.get('agent', 'generic')}{Colors.RESET}  "
                  f"🧠 记忆: {Colors.BRIGHT_GREEN}{proj.get('memory_count', 0)}{Colors.RESET}  "
                  f"🕐 更新: {Colors.DIM}{updated}{Colors.RESET}")
            print(f"      📂 路径: {Colors.DIM}{proj.get('path', '')}{Colors.RESET}")

        print(f"\n{Colors.DIM}共 {len(projects)} 个项目{Colors.RESET}\n")

    def show_search_results(self, query: str,
                            results: List[Dict[str, Any]],
                            project_id: Optional[str] = None) -> None:
        """显示搜索结果"""
        clear_screen()
        title = f"🔍 搜索结果: \"{query}\""
        if project_id:
            proj = self.store.get_project(project_id)
            if proj:
                title += f" (项目: {proj['name']})"
        print_header(title, 70)

        if not results:
            print(f"\n  {Colors.YELLOW}⚠️  未找到相关记忆{Colors.RESET}\n")
            return

        print(f"  {Colors.DIM}找到 {len(results)} 条相关记忆{Colors.RESET}")

        for i, memory in enumerate(results):
            print_memory_card(memory, i)

        print(f"\n{Colors.DIM}{'─' * 70}{Colors.RESET}\n")

    def show_project_memories(self, project_id: str,
                              category: Optional[str] = None,
                              limit: int = 20) -> None:
        """显示项目记忆列表"""
        proj = self.store.get_project(project_id)
        if not proj:
            print(f"\n  {Colors.RED}✗ 项目不存在: {project_id}{Colors.RESET}\n")
            return

        clear_screen()
        print_header(f"🧠 项目记忆: {proj['name']}", 70)

        memories = self.store.search_memories(
            project_id=project_id,
            category=category,
            limit=limit,
        )

        if not memories:
            print(f"\n  {Colors.YELLOW}⚠️  暂无记忆条目{Colors.RESET}\n")
            return

        for i, memory in enumerate(memories):
            print_memory_card(memory, i)

        print(f"\n{Colors.DIM}共 {len(memories)} 条记忆 (最多显示 {limit} 条){Colors.RESET}\n")

    def show_memory_detail(self, memory_id: int) -> None:
        """显示记忆详情"""
        memory = self.store.get_memory(memory_id)
        if not memory:
            print(f"\n  {Colors.RED}✗ 记忆不存在: {memory_id}{Colors.RESET}\n")
            return

        clear_screen()
        print_header(f"📋 记忆详情 #{memory_id}", 70)

        print_kv("标题", f"{Colors.BOLD}{memory.get('title', '')}{Colors.RESET}")
        print_kv("分类", memory.get("category", ""))
        print_kv("代理", memory.get("agent", ""))
        print_kv("来源", memory.get("source_file", ""))
        print_kv("重要性", f"{memory.get('importance', 0):.1f}")
        print_kv("标签", ", ".join(memory.get("tags", [])))
        print_kv("访问次数", str(memory.get("access_count", 0)))

        created = memory.get("created_at", 0)
        if created:
            print_kv("创建时间", time.strftime("%Y-%m-%d %H:%M:%S",
                                                time.localtime(created)))

        updated = memory.get("updated_at", 0)
        if updated:
            print_kv("更新时间", time.strftime("%Y-%m-%d %H:%M:%S",
                                                time.localtime(updated)))

        # 内容
        print_section("💬 内容")
        content = memory.get("content", "")
        if content:
            # 分行显示，限制行数
            lines = content.split("\n")
            max_lines = 50
            for line in lines[:max_lines]:
                print(f"  {Colors.WHITE}{line}{Colors.RESET}")
            if len(lines) > max_lines:
                print(f"\n  {Colors.DIM}... 还有 {len(lines) - max_lines} 行{Colors.RESET}")
        else:
            print(f"  {Colors.DIM}(空){Colors.RESET}")

        print(f"\n{Colors.DIM}{'─' * 70}{Colors.RESET}\n")

    def show_agents(self) -> None:
        """显示代理配置"""
        clear_screen()
        print_header("🤖 代理配置", 70)

        agents = self.config.list_agents()
        for i, agent in enumerate(agents):
            status = f"{Colors.BRIGHT_GREEN}●{Colors.RESET}" if agent["enabled"] \
                else f"{Colors.DIM}○{Colors.RESET}"
            print(f"\n  {status} {Colors.BOLD}{Colors.WHITE}{agent['display_name']}{Colors.RESET}")
            print(f"      {Colors.DIM}ID: {agent['name']}{Colors.RESET}")

            config = self.config.get_agent_config(agent["name"])
            if config:
                watch = ", ".join(config.get("watch_dirs", []))
                patterns = ", ".join(config.get("file_patterns", [])[:5])
                print(f"      📂 监控目录: {Colors.CYAN}{watch}{Colors.RESET}")
                print(f"      📄 文件模式: {Colors.DIM}{patterns}{Colors.RESET}")

        print(f"\n{Colors.DIM}共 {len(agents)} 个代理配置{Colors.RESET}\n")
