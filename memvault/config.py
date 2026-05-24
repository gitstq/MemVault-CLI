"""
配置管理模块 — 多代理配置管理
Multi-agent configuration management
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional


# 默认配置目录
DEFAULT_CONFIG_DIR = Path.home() / ".memvault"
DEFAULT_DB_PATH = DEFAULT_CONFIG_DIR / "memvault.db"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.json"

# 默认代理配置模板
DEFAULT_AGENTS = {
    "claude-code": {
        "name": "Claude Code",
        "watch_dirs": [".claude", "CLAUDE.md"],
        "file_patterns": ["*.md", "*.txt", "*.json"],
        "context_patterns": ["CLAUDE.md", ".claude/**"],
        "enabled": True,
    },
    "cursor": {
        "name": "Cursor",
        "watch_dirs": [".cursor", ".cursorrules"],
        "file_patterns": ["*.md", "*.txt", "*.json", ".cursorrules"],
        "context_patterns": [".cursorrules", ".cursor/**"],
        "enabled": True,
    },
    "copilot": {
        "name": "GitHub Copilot",
        "watch_dirs": [".github", ".copilot"],
        "file_patterns": ["*.md", "*.txt", "*.yml", "*.yaml"],
        "context_patterns": [".github/copilot-instructions.md"],
        "enabled": True,
    },
    "windsurf": {
        "name": "Windsurf",
        "watch_dirs": [".windsurf"],
        "file_patterns": ["*.md", "*.txt", "*.json"],
        "context_patterns": [".windsurf/**"],
        "enabled": True,
    },
    "aider": {
        "name": "Aider",
        "watch_dirs": ["."],
        "file_patterns": ["*.md", "CONVENTIONS.md", "aider.conf.yml"],
        "context_patterns": ["CONVENTIONS.md", "aider.conf.yml"],
        "enabled": True,
    },
    "generic": {
        "name": "Generic Agent",
        "watch_dirs": ["."],
        "file_patterns": ["*.md", "*.txt", "*.json", "*.yaml", "*.yml"],
        "context_patterns": ["README.md", "CONTEXT.md", ".context/**"],
        "enabled": True,
    },
}

# 默认全局配置
DEFAULT_CONFIG = {
    "version": "1.0.0",
    "db_path": str(DEFAULT_DB_PATH),
    "max_memories_per_project": 10000,
    "auto_collect": True,
    "auto_collect_interval": 300,  # 秒
    "index_update_interval": 60,   # 秒
    "search_result_limit": 20,
    "bm25_k1": 1.5,
    "bm25_b": 0.75,
    "tfidf_enabled": True,
    "bm25_enabled": True,
    "active_agents": ["claude-code", "cursor", "copilot"],
    "agents": DEFAULT_AGENTS,
    "ignored_patterns": [
        "node_modules/**",
        ".git/**",
        "__pycache__/**",
        "*.pyc",
        ".venv/**",
        "venv/**",
        "dist/**",
        "build/**",
        ".next/**",
        ".nuxt/**",
        "target/**",
    ],
    "export_format": "json",
}


class Config:
    """配置管理器"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
        self._config: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """加载配置文件，不存在则创建默认配置"""
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self._config = json.load(f)
                # 合并缺失的默认配置项
                for key, value in DEFAULT_CONFIG.items():
                    if key not in self._config:
                        self._config[key] = value
                # 合并缺失的代理配置
                if "agents" in self._config:
                    for agent_name, agent_config in DEFAULT_AGENTS.items():
                        if agent_name not in self._config["agents"]:
                            self._config["agents"][agent_name] = agent_config
            except (json.JSONDecodeError, IOError):
                self._config = dict(DEFAULT_CONFIG)
        else:
            self._config = dict(DEFAULT_CONFIG)

    def save(self) -> None:
        """保存配置到文件"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """设置配置值"""
        self._config[key] = value

    @property
    def db_path(self) -> Path:
        return Path(self._config.get("db_path", str(DEFAULT_DB_PATH)))

    @property
    def max_memories(self) -> int:
        return self._config.get("max_memories_per_project", 10000)

    @property
    def search_limit(self) -> int:
        return self._config.get("search_result_limit", 20)

    @property
    def bm25_k1(self) -> float:
        return self._config.get("bm25_k1", 1.5)

    @property
    def bm25_b(self) -> float:
        return self._config.get("bm25_b", 0.75)

    @property
    def active_agents(self) -> List[str]:
        return self._config.get("active_agents", ["claude-code", "cursor", "copilot"])

    @property
    def agents(self) -> Dict[str, Any]:
        return self._config.get("agents", DEFAULT_AGENTS)

    @property
    def ignored_patterns(self) -> List[str]:
        return self._config.get("ignored_patterns", [])

    @property
    def auto_collect(self) -> bool:
        return self._config.get("auto_collect", True)

    def get_agent_config(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """获取指定代理的配置"""
        agents = self._config.get("agents", DEFAULT_AGENTS)
        return agents.get(agent_name)

    def list_agents(self) -> List[Dict[str, Any]]:
        """列出所有可用代理"""
        result = []
        for name, config in self._config.get("agents", DEFAULT_AGENTS).items():
            result.append({
                "name": name,
                "display_name": config.get("name", name),
                "enabled": name in self.active_agents,
                "watch_dirs": config.get("watch_dirs", []),
            })
        return result

    def ensure_dirs(self) -> None:
        """确保必要的目录存在"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
