"""
MemVault-CLI 单元测试
Unit tests for MemVault-CLI
"""

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from memvault.config import Config, DEFAULT_CONFIG
from memvault.memory_store import MemoryStore
from memvault.indexer import TextProcessor, TFIDFEngine, BM25Engine, HybridSearchEngine
from memvault.collector import ContextCollector


class TestTextProcessor(unittest.TestCase):
    """文本处理器测试"""

    def test_tokenize_english(self):
        """英文分词测试"""
        tokens = TextProcessor.tokenize("Hello World Python Programming")
        self.assertIn("hello", tokens)
        self.assertIn("world", tokens)
        self.assertIn("python", tokens)
        self.assertIn("programming", tokens)

    def test_tokenize_chinese(self):
        """中文分词测试"""
        tokens = TextProcessor.tokenize("人工智能深度学习")
        self.assertIn("人工", tokens)
        self.assertIn("工智", tokens)
        self.assertIn("智能", tokens)
        self.assertIn("深度", tokens)
        self.assertIn("度学", tokens)
        self.assertIn("学习", tokens)

    def test_tokenize_mixed(self):
        """中英文混合分词测试"""
        tokens = TextProcessor.tokenize("使用Python进行AI开发")
        self.assertIn("python", tokens)
        # 中文分词产生单字和bigram
        self.assertIn("开发", tokens)
        self.assertTrue(len(tokens) > 0)

    def test_tokenize_empty(self):
        """空文本测试"""
        tokens = TextProcessor.tokenize("")
        self.assertEqual(tokens, [])

    def test_tokenize_stopwords(self):
        """停用词过滤测试"""
        tokens = TextProcessor.tokenize("the quick brown fox is a test")
        self.assertNotIn("the", tokens)
        self.assertNotIn("is", tokens)
        self.assertNotIn("a", tokens)
        self.assertIn("quick", tokens)
        self.assertIn("brown", tokens)
        self.assertIn("fox", tokens)

    def test_compute_tf(self):
        """词频计算测试"""
        tokens = ["hello", "world", "hello", "python", "hello"]
        tf = TextProcessor.compute_tf(tokens)
        self.assertEqual(tf["hello"], 3)
        self.assertEqual(tf["world"], 1)
        self.assertEqual(tf["python"], 1)

    def test_tokenize_camel_case(self):
        """驼峰命名分词测试"""
        tokens = TextProcessor.tokenize("use ReactComponent for AppState")
        self.assertIn("reactcomponent", tokens)
        self.assertIn("appstate", tokens)


class TestMemoryStore(unittest.TestCase):
    """记忆存储引擎测试"""

    def setUp(self):
        """创建临时数据库"""
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.store = MemoryStore(self.db_path)

    def tearDown(self):
        """清理临时数据库"""
        self.store.close()
        # 清理临时文件
        for f in os.listdir(self.tmp_dir):
            os.remove(os.path.join(self.tmp_dir, f))
        os.rmdir(self.tmp_dir)

    def test_init_db(self):
        """数据库初始化测试"""
        stats = self.store.get_stats()
        self.assertEqual(stats["total_memories"], 0)
        self.assertEqual(stats["total_projects"], 0)

    def test_register_project(self):
        """项目注册测试"""
        result = self.store.register_project("test_proj", "Test Project", "/tmp/test")
        self.assertTrue(result)

        proj = self.store.get_project("test_proj")
        self.assertIsNotNone(proj)
        self.assertEqual(proj["name"], "Test Project")
        self.assertEqual(proj["path"], "/tmp/test")

    def test_add_memory(self):
        """添加记忆测试"""
        mid = self.store.add_memory(
            project_id="test_proj",
            content="This is a test memory content",
            title="Test Memory",
            category="general",
            tags=["test", "unit"],
        )
        self.assertGreater(mid, 0)

        memory = self.store.get_memory(mid)
        self.assertIsNotNone(memory)
        self.assertEqual(memory["title"], "Test Memory")
        self.assertEqual(memory["content"], "This is a test memory content")
        self.assertEqual(memory["tags"], ["test", "unit"])

    def test_search_memories(self):
        """搜索记忆测试"""
        self.store.register_project("p1", "Project 1", "/tmp/p1")

        self.store.add_memory("p1", "Python Django web framework", "Django", tags=["python"])
        self.store.add_memory("p1", "JavaScript React frontend", "React", tags=["javascript"])
        self.store.add_memory("p1", "Python Flask micro framework", "Flask", tags=["python"])

        results = self.store.search_memories(project_id="p1", query="Python")
        self.assertEqual(len(results), 2)

    def test_update_memory(self):
        """更新记忆测试"""
        mid = self.store.add_memory("p1", "Original content", "Test")
        success = self.store.update_memory(mid, content="Updated content")
        self.assertTrue(success)

        memory = self.store.get_memory(mid)
        self.assertEqual(memory["content"], "Updated content")

    def test_delete_memory(self):
        """删除记忆测试"""
        mid = self.store.add_memory("p1", "To be deleted", "Test")
        success = self.store.delete_memory(mid)
        self.assertTrue(success)

        memory = self.store.get_memory(mid)
        self.assertIsNone(memory)

    def test_get_stats(self):
        """统计信息测试"""
        self.store.register_project("p1", "Project 1", "/tmp/p1")
        self.store.add_memory("p1", "Content 1", "Test 1", category="code")
        self.store.add_memory("p1", "Content 2", "Test 2", category="docs")

        stats = self.store.get_stats()
        self.assertEqual(stats["total_memories"], 2)
        self.assertEqual(stats["total_projects"], 1)
        self.assertIn("code", stats["categories"])
        self.assertIn("docs", stats["categories"])

    def test_list_projects(self):
        """项目列表测试"""
        self.store.register_project("p1", "Project 1", "/tmp/p1", "claude-code")
        self.store.register_project("p2", "Project 2", "/tmp/p2", "cursor")

        projects = self.store.list_projects()
        self.assertEqual(len(projects), 2)

        projects_filtered = self.store.list_projects(agent="claude-code")
        self.assertEqual(len(projects_filtered), 1)

    def test_delete_project(self):
        """删除项目测试"""
        self.store.register_project("p1", "Project 1", "/tmp/p1")
        self.store.add_memory("p1", "Content", "Test")

        success = self.store.delete_project("p1")
        self.assertTrue(success)

        proj = self.store.get_project("p1")
        self.assertIsNone(proj)

        memories = self.store.search_memories(project_id="p1")
        self.assertEqual(len(memories), 0)


class TestTFIDFEngine(unittest.TestCase):
    """TF-IDF引擎测试"""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.store = MemoryStore(self.db_path)
        self.engine = TFIDFEngine(self.store)

        # 添加测试数据
        self.store.register_project("p1", "Test Project", "/tmp/p1")
        self.mid1 = self.store.add_memory("p1", "Python web development with Django framework", "Django")
        self.mid2 = self.store.add_memory("p1", "JavaScript React frontend development", "React")
        self.mid3 = self.store.add_memory("p1", "Python machine learning with TensorFlow", "ML")
        self.mid4 = self.store.add_memory("p1", "Database design with PostgreSQL", "Database")

        # 建立索引
        self.engine.index_all()

    def tearDown(self):
        self.store.close()
        for f in os.listdir(self.tmp_dir):
            os.remove(os.path.join(self.tmp_dir, f))
        os.rmdir(self.tmp_dir)

    def test_index_memory(self):
        """索引记忆测试"""
        stats = self.store.get_stats()
        self.assertGreater(stats["total_indexed_terms"], 0)

    def test_search(self):
        """搜索测试"""
        results = self.engine.search("Python web")
        self.assertGreater(len(results), 0)
        # Django记忆应该排在前面
        top_id = results[0][0]
        self.assertEqual(top_id, self.mid1)

    def test_search_empty(self):
        """空搜索测试"""
        results = self.engine.search("")
        self.assertEqual(len(results), 0)

    def test_search_project_filter(self):
        """项目过滤搜索测试"""
        self.store.register_project("p2", "Other Project", "/tmp/p2")
        self.store.add_memory("p2", "Rust systems programming", "Rust")
        self.engine.index_all()

        results = self.engine.search("programming", project_id="p1")
        # p1项目中没有包含"programming"的记忆
        for mid, score in results:
            memory = self.store.get_memory(mid)
            self.assertEqual(memory["project_id"], "p1")


class TestBM25Engine(unittest.TestCase):
    """BM25引擎测试"""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.store = MemoryStore(self.db_path)
        self.tfidf_engine = TFIDFEngine(self.store)
        self.engine = BM25Engine(self.store)

        self.store.register_project("p1", "Test Project", "/tmp/p1")
        self.store.add_memory("p1", "Python Django web framework for building web applications", "Django")
        self.store.add_memory("p1", "Python Flask micro framework for REST API", "Flask")
        self.store.add_memory("p1", "JavaScript React library for user interfaces", "React")
        self.tfidf_engine.index_all()

    def tearDown(self):
        self.store.close()
        for f in os.listdir(self.tmp_dir):
            os.remove(os.path.join(self.tmp_dir, f))
        os.rmdir(self.tmp_dir)

    def test_search(self):
        """BM25搜索测试"""
        results = self.engine.search("Python web framework")
        self.assertGreater(len(results), 0)

    def test_search_relevance(self):
        """相关性排序测试"""
        results = self.engine.search("Python REST API")
        if len(results) >= 2:
            # Flask记忆应该比Django更相关（因为包含REST API）
            scores = [score for _, score in results]
            self.assertEqual(scores, sorted(scores, reverse=True))


class TestHybridSearchEngine(unittest.TestCase):
    """混合搜索引擎测试"""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.store = MemoryStore(self.db_path)
        self.engine = HybridSearchEngine(self.store)

        self.store.register_project("p1", "Test Project", "/tmp/p1")
        self.store.add_memory("p1", "Implementing user authentication with JWT tokens in Python", "Auth")
        self.store.add_memory("p1", "Building REST API endpoints with Flask framework", "API")
        self.store.add_memory("p1", "Database migration strategies for PostgreSQL", "DB")
        self.store.add_memory("p1", "Frontend React component for user dashboard", "Frontend")
        self.engine.index_all()

    def tearDown(self):
        self.store.close()
        for f in os.listdir(self.tmp_dir):
            os.remove(os.path.join(self.tmp_dir, f))
        os.rmdir(self.tmp_dir)

    def test_hybrid_search(self):
        """混合搜索测试"""
        results = self.engine.search("Python API authentication")
        self.assertGreater(len(results), 0)

    def test_result_has_score(self):
        """结果包含相关性分数"""
        results = self.engine.search("database")
        for result in results:
            self.assertIn("relevance_score", result)
            self.assertGreaterEqual(result["relevance_score"], 0)

    def test_result_ordering(self):
        """结果排序测试"""
        results = self.engine.search("React frontend")
        if len(results) >= 2:
            scores = [r["relevance_score"] for r in results]
            self.assertEqual(scores, sorted(scores, reverse=True))


class TestConfig(unittest.TestCase):
    """配置管理测试"""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.config_path = os.path.join(self.tmp_dir, "config.json")

    def tearDown(self):
        for f in os.listdir(self.tmp_dir):
            os.remove(os.path.join(self.tmp_dir, f))
        os.rmdir(self.tmp_dir)

    def test_default_config(self):
        """默认配置测试"""
        config = Config(self.config_path)
        self.assertIsNotNone(config.get("version"))
        self.assertEqual(config.get("bm25_k1"), 1.5)
        self.assertEqual(config.get("bm25_b"), 0.75)

    def test_save_and_load(self):
        """配置保存和加载测试"""
        config = Config(self.config_path)
        config.set("custom_key", "custom_value")
        config.save()

        config2 = Config(self.config_path)
        self.assertEqual(config2.get("custom_key"), "custom_value")

    def test_get_agent_config(self):
        """代理配置测试"""
        config = Config(self.config_path)
        agent = config.get_agent_config("claude-code")
        self.assertIsNotNone(agent)
        self.assertEqual(agent["name"], "Claude Code")

    def test_list_agents(self):
        """代理列表测试"""
        config = Config(self.config_path)
        agents = config.list_agents()
        self.assertGreater(len(agents), 0)


class TestContextCollector(unittest.TestCase):
    """上下文采集器测试"""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.config_path = os.path.join(self.tmp_dir, "config.json")
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.project_dir = tempfile.mkdtemp()

        # 创建测试文件
        (Path(self.project_dir) / "README.md").write_text("# Test Project\n\nA test project for MemVault.", encoding="utf-8")
        (Path(self.project_dir) / "CLAUDE.md").write_text("# Project Context\n\nThis project uses Python.", encoding="utf-8")
        (Path(self.project_dir) / "main.py").write_text("print('Hello World')", encoding="utf-8")

        self.config = Config(self.config_path)
        self.store = MemoryStore(self.db_path)
        self.collector = ContextCollector(self.config, self.store)

    def tearDown(self):
        self.store.close()
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)
        shutil.rmtree(self.project_dir, ignore_errors=True)

    def test_collect_project(self):
        """项目采集测试"""
        # 创建更多可匹配的文件
        test_file = Path(self.project_dir) / "test.json"
        test_file.write_text('{"name": "test"}', encoding="utf-8")
        stats = self.collector.collect_project(self.project_dir, agent="claude-code")
        self.assertGreater(stats.get("total_memories_added", 0), 0)
        self.assertGreater(stats.get("total_files_scanned", 0), 0)

    def test_collect_nonexistent_path(self):
        """不存在的路径测试"""
        stats = self.collector.collect_project("/nonexistent/path/12345")
        self.assertIn("error", stats)


if __name__ == "__main__":
    unittest.main()
