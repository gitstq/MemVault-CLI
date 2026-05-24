"""
记忆存储引擎 — SQLite持久化存储
Memory storage engine with SQLite persistence
"""

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class MemoryStore:
    """SQLite记忆存储引擎"""

    SCHEMA_VERSION = 1

    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self) -> None:
        """初始化数据库表结构"""
        self._conn = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False,
            timeout=10.0,
        )
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA cache_size=-64000")  # 64MB缓存
        self._conn.row_factory = sqlite3.Row

        cursor = self._conn.cursor()

        # 记忆表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                agent TEXT NOT NULL DEFAULT 'generic',
                category TEXT NOT NULL DEFAULT 'general',
                title TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                source_file TEXT,
                source_type TEXT DEFAULT 'file',
                tags TEXT DEFAULT '[]',
                importance REAL DEFAULT 0.5,
                access_count INTEGER DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                expires_at REAL,
                metadata TEXT DEFAULT '{}'
            )
        """)

        # 项目表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                path TEXT NOT NULL,
                agent TEXT NOT NULL DEFAULT 'generic',
                memory_count INTEGER DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                metadata TEXT DEFAULT '{}'
            )
        """)

        # 索引表（TF-IDF词频数据）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inverted_index (
                term TEXT NOT NULL,
                memory_id INTEGER NOT NULL,
                tf REAL NOT NULL DEFAULT 0.0,
                positions TEXT DEFAULT '[]',
                PRIMARY KEY (term, memory_id),
                FOREIGN KEY (memory_id) REFERENCES memories(id) ON DELETE CASCADE
            )
        """)

        # 文档频率表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS doc_frequency (
                term TEXT PRIMARY KEY,
                df INTEGER NOT NULL DEFAULT 0
            )
        """)

        # BM25统计表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bm25_stats (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                total_docs INTEGER DEFAULT 0,
                avg_dl REAL DEFAULT 0.0,
                updated_at REAL NOT NULL
            )
        """)

        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_agent ON memories(agent)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_created ON memories(created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_importance ON memories(importance)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_inverted_term ON inverted_index(term)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_projects_path ON projects(path)")

        # 初始化BM25统计
        cursor.execute("""
            INSERT OR IGNORE INTO bm25_stats (id, total_docs, avg_dl, updated_at)
            VALUES (1, 0, 0.0, ?)
        """, (time.time(),))

        self._conn.commit()

    def close(self) -> None:
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    # ==================== 项目管理 ====================

    def register_project(self, project_id: str, name: str, path: str,
                         agent: str = "generic") -> bool:
        """注册项目"""
        now = time.time()
        try:
            self._conn.execute("""
                INSERT OR REPLACE INTO projects (id, name, path, agent, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (project_id, name, path, agent, now, now))
            self._conn.commit()
            return True
        except sqlite3.Error:
            return False

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """获取项目信息"""
        row = self._conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if row:
            return dict(row)
        return None

    def list_projects(self, agent: Optional[str] = None) -> List[Dict[str, Any]]:
        """列出所有项目"""
        if agent:
            rows = self._conn.execute(
                "SELECT * FROM projects WHERE agent = ? ORDER BY updated_at DESC",
                (agent,)
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM projects ORDER BY updated_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_project(self, project_id: str) -> bool:
        """删除项目及其所有记忆"""
        try:
            self._conn.execute("DELETE FROM memories WHERE project_id = ?", (project_id,))
            self._conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            self._conn.commit()
            return True
        except sqlite3.Error:
            return False

    def update_project_memory_count(self, project_id: str) -> None:
        """更新项目的记忆计数"""
        count = self._conn.execute(
            "SELECT COUNT(*) FROM memories WHERE project_id = ?",
            (project_id,)
        ).fetchone()[0]
        self._conn.execute(
            "UPDATE projects SET memory_count = ?, updated_at = ? WHERE id = ?",
            (count, time.time(), project_id)
        )
        self._conn.commit()

    # ==================== 记忆管理 ====================

    def add_memory(self, project_id: str, content: str, title: str = "",
                   agent: str = "generic", category: str = "general",
                   source_file: Optional[str] = None,
                   source_type: str = "file",
                   tags: Optional[List[str]] = None,
                   importance: float = 0.5,
                   expires_at: Optional[float] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> int:
        """添加记忆条目，返回记忆ID"""
        now = time.time()
        tags_json = json.dumps(tags or [], ensure_ascii=False)
        metadata_json = json.dumps(metadata or {}, ensure_ascii=False)

        cursor = self._conn.execute("""
            INSERT INTO memories (project_id, agent, category, title, content,
                                  source_file, source_type, tags, importance,
                                  access_count, created_at, updated_at, expires_at, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
        """, (project_id, agent, category, title, content, source_file, source_type,
              tags_json, importance, now, now, expires_at, metadata_json))
        self._conn.commit()

        memory_id = cursor.lastrowid
        self.update_project_memory_count(project_id)
        return memory_id

    def get_memory(self, memory_id: int) -> Optional[Dict[str, Any]]:
        """获取单条记忆"""
        row = self._conn.execute(
            "SELECT * FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
        if row:
            result = dict(row)
            result["tags"] = json.loads(result.get("tags", "[]"))
            result["metadata"] = json.loads(result.get("metadata", "{}"))
            # 更新访问计数
            self._conn.execute(
                "UPDATE memories SET access_count = access_count + 1 WHERE id = ?",
                (memory_id,)
            )
            self._conn.commit()
            return result
        return None

    def search_memories(self, project_id: Optional[str] = None,
                        agent: Optional[str] = None,
                        category: Optional[str] = None,
                        query: Optional[str] = None,
                        tags: Optional[List[str]] = None,
                        limit: int = 20,
                        offset: int = 0) -> List[Dict[str, Any]]:
        """搜索记忆条目"""
        conditions = []
        params = []

        if project_id:
            conditions.append("project_id = ?")
            params.append(project_id)
        if agent:
            conditions.append("agent = ?")
            params.append(agent)
        if category:
            conditions.append("category = ?")
            params.append(category)
        if query:
            conditions.append("(title LIKE ? OR content LIKE ?)")
            params.extend([f"%{query}%", f"%{query}%"])
        if tags:
            for tag in tags:
                conditions.append("tags LIKE ?")
                params.append(f'%"{tag}"%')

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        rows = self._conn.execute(f"""
            SELECT * FROM memories
            WHERE {where_clause}
            ORDER BY importance DESC, updated_at DESC
            LIMIT ? OFFSET ?
        """, params + [limit, offset]).fetchall()

        results = []
        for row in rows:
            result = dict(row)
            result["tags"] = json.loads(result.get("tags", "[]"))
            result["metadata"] = json.loads(result.get("metadata", "{}"))
            results.append(result)
        return results

    def update_memory(self, memory_id: int, **kwargs: Any) -> bool:
        """更新记忆条目"""
        allowed_fields = {"title", "content", "category", "tags", "importance",
                          "expires_at", "metadata"}
        updates = []
        params = []

        for key, value in kwargs.items():
            if key in allowed_fields:
                if key in ("tags", "metadata"):
                    value = json.dumps(value, ensure_ascii=False)
                updates.append(f"{key} = ?")
                params.append(value)

        if not updates:
            return False

        updates.append("updated_at = ?")
        params.append(time.time())
        params.append(memory_id)

        try:
            self._conn.execute(
                f"UPDATE memories SET {', '.join(updates)} WHERE id = ?",
                params
            )
            self._conn.commit()
            return True
        except sqlite3.Error:
            return False

    def delete_memory(self, memory_id: int) -> bool:
        """删除记忆条目"""
        try:
            memory = self.get_memory(memory_id)
            self._conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            self._conn.execute(
                "DELETE FROM inverted_index WHERE memory_id = ?", (memory_id,)
            )
            self._conn.commit()
            if memory:
                self.update_project_memory_count(memory["project_id"])
            return True
        except sqlite3.Error:
            return False

    def get_memories_by_ids(self, memory_ids: List[int]) -> List[Dict[str, Any]]:
        """根据ID列表批量获取记忆"""
        if not memory_ids:
            return []
        placeholders = ",".join("?" * len(memory_ids))
        rows = self._conn.execute(
            f"SELECT * FROM memories WHERE id IN ({placeholders})",
            memory_ids
        ).fetchall()
        results = []
        for row in rows:
            result = dict(row)
            result["tags"] = json.loads(result.get("tags", "[]"))
            result["metadata"] = json.loads(result.get("metadata", "{}"))
            results.append(result)
        return results

    def get_all_memory_ids(self, project_id: Optional[str] = None) -> List[int]:
        """获取所有记忆ID"""
        if project_id:
            rows = self._conn.execute(
                "SELECT id FROM memories WHERE project_id = ?", (project_id,)
            ).fetchall()
        else:
            rows = self._conn.execute("SELECT id FROM memories").fetchall()
        return [r["id"] for r in rows]

    def get_memory_content(self, memory_id: int) -> Optional[str]:
        """获取记忆内容（用于索引）"""
        row = self._conn.execute(
            "SELECT content FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
        return row["content"] if row else None

    # ==================== 统计信息 ====================

    def get_stats(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        total_memories = self._conn.execute(
            "SELECT COUNT(*) FROM memories"
        ).fetchone()[0]

        total_projects = self._conn.execute(
            "SELECT COUNT(*) FROM projects"
        ).fetchone()[0]

        total_terms = self._conn.execute(
            "SELECT COUNT(*) FROM doc_frequency"
        ).fetchone()[0]

        category_stats = self._conn.execute("""
            SELECT category, COUNT(*) as count FROM memories
            GROUP BY category ORDER BY count DESC
        """).fetchall()

        agent_stats = self._conn.execute("""
            SELECT agent, COUNT(*) as count FROM memories
            GROUP BY agent ORDER BY count DESC
        """).fetchall()

        # 数据库文件大小
        db_size = self.db_path.stat().st_size if self.db_path.exists() else 0

        return {
            "total_memories": total_memories,
            "total_projects": total_projects,
            "total_indexed_terms": total_terms,
            "db_size_bytes": db_size,
            "db_size_human": self._format_size(db_size),
            "categories": {r["category"]: r["count"] for r in category_stats},
            "agents": {r["agent"]: r["count"] for r in agent_stats},
        }

    def cleanup_expired(self) -> int:
        """清理过期记忆，返回清理数量"""
        now = time.time()
        cursor = self._conn.execute(
            "DELETE FROM memories WHERE expires_at IS NOT NULL AND expires_at < ?",
            (now,)
        )
        self._conn.commit()
        return cursor.rowcount

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ("B", "KB", "MB", "GB"):
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"
