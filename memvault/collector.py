"""
上下文采集器 — 自动采集AI代理工作上下文
Context collector for AI coding agents
"""

import fnmatch
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .config import Config
from .memory_store import MemoryStore


class ContextCollector:
    """AI代理工作上下文采集器"""

    # 文件大小上限（10MB）
    MAX_FILE_SIZE = 10 * 1024 * 1024

    # 支持的文件类型
    SUPPORTED_EXTENSIONS = {
        ".md", ".txt", ".json", ".yaml", ".yml", ".toml",
        ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs",
        ".java", ".kt", ".swift", ".c", ".cpp", ".h", ".hpp",
        ".sh", ".bash", ".zsh", ".ps1",
        ".html", ".css", ".scss", ".less",
        ".sql", ".graphql",
        ".env", ".ini", ".cfg", ".conf",
        ".cursorrules", ".clinerules",
    }

    def __init__(self, config: Config, store: MemoryStore):
        self.config = config
        self.store = store
        self._ignored_cache: Optional[Set[str]] = None

    def collect_project(self, project_path: str, agent: str = "generic",
                        project_id: Optional[str] = None) -> Dict[str, Any]:
        """
        采集指定项目的上下文
        返回采集统计信息
        """
        project_path = Path(project_path).resolve()
        if not project_path.exists():
            return {"error": f"项目路径不存在: {project_path}"}

        # 生成项目ID
        if not project_id:
            project_id = self._generate_project_id(project_path)

        # 注册项目
        project_name = project_path.name
        self.store.register_project(project_id, project_name, str(project_path), agent)

        # 获取代理配置
        agent_config = self.config.get_agent_config(agent)
        if not agent_config:
            agent_config = self.config.get_agent_config("generic") or {}

        # 扫描文件
        watch_dirs = agent_config.get("watch_dirs", ["."])
        file_patterns = agent_config.get("file_patterns", ["*.md", "*.txt"])
        context_patterns = agent_config.get("context_patterns", [])

        collected = {
            "project_id": project_id,
            "project_name": project_name,
            "agent": agent,
            "total_files_scanned": 0,
            "total_memories_added": 0,
            "total_skipped": 0,
            "categories": {},
            "errors": [],
        }

        for watch_dir in watch_dirs:
            watch_path = project_path / watch_dir
            if not watch_path.exists():
                continue

            # 如果是文件直接处理，如果是目录则遍历
            if watch_path.is_file():
                collected["total_files_scanned"] += 1
                try:
                    result = self._process_file(
                        watch_path, project_id, agent,
                        file_patterns, context_patterns,
                        project_path
                    )
                    if result:
                        collected["total_memories_added"] += 1
                        cat = result.get("category", "general")
                        collected["categories"][cat] = (
                            collected["categories"].get(cat, 0) + 1
                        )
                    else:
                        collected["total_skipped"] += 1
                except Exception as e:
                    collected["errors"].append(f"{watch_path}: {str(e)}")
                    collected["total_skipped"] += 1
                continue

            for root, dirs, files in os.walk(watch_path):
                # 过滤忽略目录
                dirs[:] = [d for d in dirs if not self._is_ignored(d)]

                for filename in files:
                    collected["total_files_scanned"] += 1
                    filepath = Path(root) / filename

                    try:
                        result = self._process_file(
                            filepath, project_id, agent,
                            file_patterns, context_patterns,
                            project_path
                        )
                        if result:
                            collected["total_memories_added"] += 1
                            cat = result.get("category", "general")
                            collected["categories"][cat] = (
                                collected["categories"].get(cat, 0) + 1
                            )
                        else:
                            collected["total_skipped"] += 1
                    except Exception as e:
                        collected["errors"].append(f"{filepath}: {str(e)}")
                        collected["total_skipped"] += 1

        return collected

    def _process_file(self, filepath: Path, project_id: str, agent: str,
                      file_patterns: List[str], context_patterns: List[str],
                      project_root: Path) -> Optional[Dict[str, Any]]:
        """处理单个文件"""
        # 检查文件大小
        try:
            file_size = filepath.stat().st_size
            if file_size > self.MAX_FILE_SIZE:
                return None
            if file_size == 0:
                return None
        except OSError:
            return None

        # 检查文件扩展名
        ext = filepath.suffix.lower()
        filename = filepath.name

        # 检查是否匹配文件模式
        matched = False
        for pattern in file_patterns:
            if fnmatch.fnmatch(filename, pattern) or fnmatch.fnmatch(ext, pattern):
                matched = True
                break

        # 检查特殊文件名
        special_files = {".cursorrules", ".clinerules", "CLAUDE.md",
                         "CONVENTIONS.md", "CONTEXT.md", ".context"}
        if filename in special_files or ext in special_files:
            matched = True

        if not matched:
            return None

        # 检查是否为上下文文件
        rel_path = str(filepath.relative_to(project_root))
        is_context = any(
            fnmatch.fnmatch(rel_path, p) or fnmatch.fnmatch(filename, p)
            for p in context_patterns
        )

        # 读取文件内容
        try:
            content = filepath.read_text(encoding="utf-8", errors="replace")
        except (IOError, UnicodeDecodeError):
            return None

        if not content.strip():
            return None

        # 确定分类
        category = self._classify_file(filepath, is_context)

        # 确定重要性
        importance = self._calculate_importance(filepath, is_context, file_size)

        # 生成标签
        tags = self._generate_tags(filepath, category)

        # 添加记忆
        title = f"[{category}] {filename}"
        memory_id = self.store.add_memory(
            project_id=project_id,
            content=content,
            title=title,
            agent=agent,
            category=category,
            source_file=rel_path,
            source_type="file",
            tags=tags,
            importance=importance,
            metadata={"file_size": file_size, "extension": ext},
        )

        return {
            "memory_id": memory_id,
            "category": category,
            "importance": importance,
        }

    def _classify_file(self, filepath: Path, is_context: bool) -> str:
        """文件分类"""
        filename = filepath.name.lower()
        ext = filepath.suffix.lower()

        if is_context:
            return "context"

        # 项目配置
        config_files = {
            "package.json", "setup.py", "pyproject.toml", "cargo.toml",
            "go.mod", "pom.xml", "build.gradle", "Gemfile", "composer.json",
            "tsconfig.json", ".eslintrc", ".prettierrc", "webpack.config.js",
            "vite.config.ts", "next.config.js", "tailwind.config.js",
            "Makefile", "Dockerfile", "docker-compose.yml",
        }
        if filename in config_files:
            return "config"

        # 文档
        doc_files = {"readme.md", "readme", "changelog.md", "changes.md",
                     "contributing.md", "authors.md", "license", "license.md"}
        if filename in doc_files or filepath.parent.name.lower() in {"docs", "doc", "documentation"}:
            return "documentation"

        # 源代码
        code_extensions = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs",
                           ".java", ".kt", ".swift", ".c", ".cpp", ".h", ".hpp"}
        if ext in code_extensions:
            return "source_code"

        # 测试
        if "test" in filename.lower() or filepath.parent.name.lower() in {"tests", "test", "__tests__"}:
            return "test"

        # 环境配置
        if filename.startswith(".env") or filename in {".gitignore", ".dockerignore"}:
            return "environment"

        # API/路由
        if filepath.parent.name.lower() in {"api", "routes", "controllers", "handlers"}:
            return "api"

        # 数据库
        if ext in {".sql"} or filepath.parent.name.lower() in {"migrations", "seeds", "db"}:
            return "database"

        return "general"

    def _calculate_importance(self, filepath: Path, is_context: bool,
                              file_size: int) -> float:
        """计算文件重要性分数 (0.0-1.0)"""
        score = 0.3  # 基础分

        filename = filepath.name.lower()

        # 上下文文件高权重
        if is_context:
            score += 0.4

        # 特殊文件高权重
        high_importance = {"readme.md", "package.json", "pyproject.toml",
                           "cargo.toml", "go.mod", ".cursorrules", "claudemd",
                           "claude.md", "conventions.md", "context.md"}
        if filename in high_importance:
            score += 0.2

        # 源代码中等权重
        code_extensions = {".py", ".js", ".ts", ".go", ".rs"}
        if filepath.suffix.lower() in code_extensions:
            score += 0.1

        # 文件大小适中（不太小也不太大）
        if 100 < file_size < 50000:
            score += 0.05

        return min(score, 1.0)

    def _generate_tags(self, filepath: Path, category: str) -> List[str]:
        """生成标签"""
        tags = [category]
        ext = filepath.suffix.lower()

        # 语言标签
        lang_map = {
            ".py": "python", ".js": "javascript", ".ts": "typescript",
            ".tsx": "react", ".jsx": "react", ".go": "go", ".rs": "rust",
            ".java": "java", ".kt": "kotlin", ".swift": "swift",
            ".c": "c", ".cpp": "cpp", ".html": "html", ".css": "css",
            ".sql": "sql", ".sh": "shell", ".md": "markdown",
        }
        if ext in lang_map:
            tags.append(lang_map[ext])

        # 目录标签
        parent = filepath.parent.name.lower()
        if parent in {"src", "lib", "core", "pkg"}:
            tags.append("core")
        elif parent in {"api", "routes"}:
            tags.append("api")
        elif parent in {"tests", "test"}:
            tags.append("test")
        elif parent in {"docs", "doc"}:
            tags.append("docs")
        elif parent in {"config", "conf"}:
            tags.append("config")

        return list(set(tags))

    def _is_ignored(self, path: str) -> bool:
        """检查路径是否被忽略"""
        if self._ignored_cache is None:
            self._ignored_cache = set(self.config.ignored_patterns)

        for pattern in self._ignored_cache:
            if fnmatch.fnmatch(path, pattern):
                return True
        return False

    def _generate_project_id(self, project_path: Path) -> str:
        """生成项目唯一ID"""
        path_str = str(project_path)
        # 使用路径的简单哈希作为ID
        hash_val = hash(path_str) & 0xFFFFFFFF
        return f"{project_path.name}_{hash_val:08x}"

    def watch_and_collect(self, project_path: str, agent: str = "generic",
                          interval: float = 5.0, max_rounds: int = 0) -> None:
        """
        持续监控项目变化并采集
        interval: 检查间隔（秒）
        max_rounds: 最大轮次，0表示无限
        """
        import time as _time

        project_id = self._generate_project_id(Path(project_path).resolve())
        round_count = 0

        while True:
            round_count += 1
            if max_rounds > 0 and round_count > max_rounds:
                break

            try:
                stats = self.collect_project(project_path, agent, project_id)
                added = stats.get("total_memories_added", 0)
                if added > 0:
                    print(f"[{self._timestamp()}] 采集完成: +{added} 条记忆")
            except Exception as e:
                print(f"[{self._timestamp()}] 采集错误: {e}")

            _time.sleep(interval)

    @staticmethod
    def _timestamp() -> str:
        """获取当前时间戳字符串"""
        return time.strftime("%H:%M:%S")
