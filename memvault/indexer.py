"""
TF-IDF + BM25 混合索引与检索引擎
Hybrid TF-IDF + BM25 indexing and retrieval engine

零外部依赖 · 纯Python标准库实现
"""

import json
import math
import re
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .memory_store import MemoryStore


# ==================== 文本处理工具 ====================

class TextProcessor:
    """文本预处理与分词"""

    # 英文停用词
    EN_STOP_WORDS: Set[str] = {
        "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "shall", "can", "need", "dare", "ought",
        "used", "to", "of", "in", "for", "on", "with", "at", "by", "from",
        "as", "into", "through", "during", "before", "after", "above", "below",
        "between", "out", "off", "over", "under", "again", "further", "then",
        "once", "here", "there", "when", "where", "why", "how", "all", "both",
        "each", "few", "more", "most", "other", "some", "such", "no", "nor",
        "not", "only", "own", "same", "so", "than", "too", "very", "just",
        "because", "but", "and", "or", "if", "while", "that", "this", "it",
        "its", "i", "me", "my", "we", "our", "you", "your", "he", "him",
        "his", "she", "her", "they", "them", "their", "what", "which", "who",
        "whom", "these", "those", "about", "up", "also",
    }

    # 中文停用词
    ZH_STOP_WORDS: Set[str] = {
        "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都",
        "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你",
        "会", "着", "没有", "看", "好", "自己", "这", "他", "她", "它",
        "们", "那", "被", "从", "把", "对", "让", "用", "为", "与",
        "而", "但", "又", "或", "如", "将", "已", "所", "能", "可以",
        "这个", "那个", "什么", "怎么", "如何", "为什么", "因为", "所以",
        "如果", "虽然", "但是", "然后", "还是", "只是", "不过", "而且",
        "以及", "通过", "进行", "使用", "包括", "其中", "关于", "或者",
        "其他", "这些", "那些", "一些", "每个", "所有", "任何", "之间",
    }

    @classmethod
    def tokenize(cls, text: str) -> List[str]:
        """
        分词：支持中英文混合文本
        英文按空格/标点分词，中文按字符bigram分词
        """
        if not text:
            return []

        tokens = []

        # 提取中文片段和英文片段
        # 中文按单字+bigram分词
        zh_pattern = re.compile(r'[\u4e00-\u9fff]+')
        en_pattern = re.compile(r'[a-zA-Z][a-zA-Z0-9_-]*')

        for zh_match in zh_pattern.finditer(text):
            segment = zh_match.group()
            # 单字
            for char in segment:
                if char not in cls.ZH_STOP_WORDS:
                    tokens.append(char.lower())
            # bigram
            for i in range(len(segment) - 1):
                bigram = segment[i:i + 2].lower()
                if bigram not in cls.ZH_STOP_WORDS:
                    tokens.append(bigram)

        for en_match in en_pattern.finditer(text):
            word = en_match.group().lower()
            if word not in cls.EN_STOP_WORDS and len(word) > 1:
                tokens.append(word)

        # 提取数字和特殊标识符（如版本号、API名称等）
        special_pattern = re.compile(
            r'\b[A-Z]{2,}\b|'  # 大写缩写
            r'\b\d+\.\d+\b|'    # 版本号
            r'\b[A-Z][a-z]+[A-Z][a-zA-Z]*\b'  # 驼峰命名
        )
        for sp_match in special_pattern.finditer(text):
            token = sp_match.group().lower()
            if token not in tokens:
                tokens.append(token)

        return tokens

    @classmethod
    def compute_tf(cls, tokens: List[str]) -> Counter:
        """计算词频(Term Frequency)"""
        return Counter(tokens)


# ==================== TF-IDF 引擎 ====================

class TFIDFEngine:
    """TF-IDF 检索引擎"""

    def __init__(self, store: MemoryStore):
        self.store = store
        self._processor = TextProcessor()

    def index_memory(self, memory_id: int, content: str) -> None:
        """为单条记忆建立TF-IDF索引"""
        tokens = self._processor.tokenize(content)
        if not tokens:
            return

        tf = self._processor.compute_tf(tokens)
        total_terms = len(tokens)

        # 写入倒排索引
        for term, count in tf.items():
            tf_value = count / total_terms if total_terms > 0 else 0
            positions = [i for i, t in enumerate(tokens) if t == term]

            try:
                self.store._conn.execute("""
                    INSERT OR REPLACE INTO inverted_index (term, memory_id, tf, positions)
                    VALUES (?, ?, ?, ?)
                """, (term, memory_id, tf_value, json.dumps(positions)))
            except sqlite3.Error:
                pass

        # 更新文档频率
        unique_terms = set(tokens)
        for term in unique_terms:
            try:
                self.store._conn.execute("""
                    INSERT INTO doc_frequency (term, df) VALUES (?, 1)
                    ON CONFLICT(term) DO UPDATE SET df = df + 1
                """, (term,))
            except sqlite3.Error:
                pass

        self.store._conn.commit()

    def index_all(self, project_id: Optional[str] = None) -> int:
        """重建所有记忆的索引，返回索引数量"""
        memory_ids = self.store.get_all_memory_ids(project_id)
        count = 0

        # 清除旧索引
        if project_id:
            memories = self.store.search_memories(project_id=project_id, limit=100000)
            ids = [m["id"] for m in memories]
            if ids:
                placeholders = ",".join("?" * len(ids))
                self.store._conn.execute(
                    f"DELETE FROM inverted_index WHERE memory_id IN ({placeholders})",
                    ids
                )
        else:
            self.store._conn.execute("DELETE FROM inverted_index")
            self.store._conn.execute("DELETE FROM doc_frequency")

        self.store._conn.commit()

        # 重建索引
        for mid in memory_ids:
            content = self.store.get_memory_content(mid)
            if content:
                self.index_memory(mid, content)
                count += 1

        # 更新BM25统计
        self._update_bm25_stats()
        return count

    def search(self, query: str, limit: int = 20,
               project_id: Optional[str] = None) -> List[Tuple[int, float]]:
        """
        TF-IDF搜索，返回 [(memory_id, score), ...]
        """
        query_tokens = self._processor.tokenize(query)
        if not query_tokens:
            return []

        query_tf = self._processor.compute_tf(query_tokens)
        query_terms = set(query_tokens)

        # 获取总文档数
        total_docs = self.store._conn.execute(
            "SELECT COUNT(*) FROM memories"
        ).fetchone()[0]

        if total_docs == 0:
            return []

        # 计算查询向量
        query_vector: Dict[str, float] = {}
        for term in query_terms:
            df_row = self.store._conn.execute(
                "SELECT df FROM doc_frequency WHERE term = ?", (term,)
            ).fetchone()
            if df_row:
                df = df_row["df"]
                idf = math.log((total_docs + 1) / (df + 1)) + 1
                tf = query_tf.get(term, 0)
                query_vector[term] = tf * idf

        if not query_vector:
            return []

        # 获取包含查询词的文档
        term_placeholders = ",".join("?" * len(query_terms))
        rows = self.store._conn.execute(f"""
            SELECT memory_id, term, tf FROM inverted_index
            WHERE term IN ({term_placeholders})
        """, list(query_terms)).fetchall()

        # 计算文档得分
        doc_scores: Dict[int, float] = defaultdict(float)
        for row in rows:
            mid = row["memory_id"]
            term = row["term"]
            tf = row["tf"]

            df_row = self.store._conn.execute(
                "SELECT df FROM doc_frequency WHERE term = ?", (term,)
            ).fetchone()
            if df_row:
                idf = math.log((total_docs + 1) / (df_row["df"] + 1)) + 1
                doc_scores[mid] += tf * idf * query_vector.get(term, 0)

        # 过滤项目
        if project_id:
            project_memories = self.store.search_memories(
                project_id=project_id, limit=100000
            )
            project_ids = {m["id"] for m in project_memories}
            doc_scores = {
                mid: score for mid, score in doc_scores.items()
                if mid in project_ids
            }

        # 排序并返回
        sorted_scores = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_scores[:limit]

    def _update_bm25_stats(self) -> None:
        """更新BM25统计信息"""
        total_docs = self.store._conn.execute(
            "SELECT COUNT(*) FROM memories"
        ).fetchone()[0]

        avg_dl_row = self.store._conn.execute("""
            SELECT AVG(LENGTH(content)) as avg_dl FROM memories
        """).fetchone()
        avg_dl = avg_dl_row["avg_dl"] if avg_dl_row else 0.0

        self.store._conn.execute("""
            UPDATE bm25_stats SET total_docs = ?, avg_dl = ?, updated_at = ? WHERE id = 1
        """, (total_docs, avg_dl, time.time()))
        self.store._conn.commit()


# ==================== BM25 引擎 ====================

class BM25Engine:
    """BM25 检索引擎"""

    def __init__(self, store: MemoryStore, k1: float = 1.5, b: float = 0.75):
        self.store = store
        self.k1 = k1
        self.b = b
        self._processor = TextProcessor()

    def search(self, query: str, limit: int = 20,
               project_id: Optional[str] = None) -> List[Tuple[int, float]]:
        """
        BM25搜索，返回 [(memory_id, score), ...]
        """
        query_tokens = self._processor.tokenize(query)
        if not query_tokens:
            return []

        query_terms = set(query_tokens)

        # 获取BM25统计
        stats = self.store._conn.execute(
            "SELECT * FROM bm25_stats WHERE id = 1"
        ).fetchone()
        if not stats:
            return []

        total_docs = stats["total_docs"]
        avg_dl = stats["avg_dl"]

        if total_docs == 0 or avg_dl == 0:
            return []

        # 获取包含查询词的文档
        term_placeholders = ",".join("?" * len(query_terms))
        rows = self.store._conn.execute(f"""
            SELECT ii.memory_id, ii.term, ii.tf, LENGTH(m.content) as dl
            FROM inverted_index ii
            JOIN memories m ON ii.memory_id = m.id
            WHERE ii.term IN ({term_placeholders})
        """, list(query_terms)).fetchall()

        # 计算BM25得分
        doc_scores: Dict[int, float] = defaultdict(float)
        doc_lengths: Dict[int, int] = {}

        for row in rows:
            mid = row["memory_id"]
            term = row["term"]
            tf = row["tf"]
            dl = row["dl"]
            doc_lengths[mid] = dl

            # 获取文档频率
            df_row = self.store._conn.execute(
                "SELECT df FROM doc_frequency WHERE term = ?", (term,)
            ).fetchone()
            if not df_row:
                continue

            df = df_row["df"]
            idf = math.log((total_docs - df + 0.5) / (df + 0.5) + 1)

            # BM25评分公式
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (1 - self.b + self.b * dl / avg_dl)
            doc_scores[mid] += idf * numerator / denominator

        # 过滤项目
        if project_id:
            project_memories = self.store.search_memories(
                project_id=project_id, limit=100000
            )
            project_ids = {m["id"] for m in project_memories}
            doc_scores = {
                mid: score for mid, score in doc_scores.items()
                if mid in project_ids
            }

        sorted_scores = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_scores[:limit]


# ==================== 混合检索引擎 ====================

class HybridSearchEngine:
    """TF-IDF + BM25 混合检索引擎"""

    def __init__(self, store: MemoryStore, tfidf_weight: float = 0.4,
                 bm25_weight: float = 0.6, bm25_k1: float = 1.5,
                 bm25_b: float = 0.75):
        self.store = store
        self.tfidf = TFIDFEngine(store)
        self.bm25 = BM25Engine(store, k1=bm25_k1, b=bm25_b)
        self.tfidf_weight = tfidf_weight
        self.bm25_weight = bm25_weight

    def search(self, query: str, limit: int = 20,
               project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        混合搜索，返回排序后的记忆列表
        """
        # TF-IDF搜索
        tfidf_results = self.tfidf.search(query, limit=limit * 2, project_id=project_id)
        tfidf_scores = {mid: score for mid, score in tfidf_results}

        # BM25搜索
        bm25_results = self.bm25.search(query, limit=limit * 2, project_id=project_id)
        bm25_scores = {mid: score for mid, score in bm25_results}

        # 合并得分
        all_ids = set(tfidf_scores.keys()) | set(bm25_scores.keys())
        combined_scores: Dict[int, float] = {}

        # 归一化
        max_tfidf = max(tfidf_scores.values()) if tfidf_scores else 1.0
        max_bm25 = max(bm25_scores.values()) if bm25_scores else 1.0

        for mid in all_ids:
            tfidf_norm = tfidf_scores.get(mid, 0) / max_tfidf if max_tfidf > 0 else 0
            bm25_norm = bm25_scores.get(mid, 0) / max_bm25 if max_bm25 > 0 else 0
            combined_scores[mid] = (
                self.tfidf_weight * tfidf_norm +
                self.bm25_weight * bm25_norm
            )

        # 排序
        sorted_ids = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
        top_ids = [mid for mid, _ in sorted_ids[:limit]]

        # 获取完整记忆数据
        memories = self.store.get_memories_by_ids(top_ids)

        # 按得分排序
        memory_map = {m["id"]: m for m in memories}
        result = []
        for mid, score in sorted_ids[:limit]:
            if mid in memory_map:
                memory_map[mid]["relevance_score"] = round(score, 4)
                result.append(memory_map[mid])

        return result

    def index_memory(self, memory_id: int, content: str) -> None:
        """为记忆建立索引"""
        self.tfidf.index_memory(memory_id, content)

    def index_all(self, project_id: Optional[str] = None) -> int:
        """重建所有索引"""
        return self.tfidf.index_all(project_id)
