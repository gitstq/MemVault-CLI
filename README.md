# 🧠 MemVault-CLI

**轻量级终端AI上下文记忆引擎 | Lightweight Terminal AI Context Memory Engine**

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

---

<a href="https://github.com/gitstq/MemVault-CLI"><img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python"></a>
<a href="https://github.com/gitstq/MemVault-CLI"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License"></a>
<a href="https://github.com/gitstq/MemVault-CLI"><img src="https://img.shields.io/badge/Zero_Dependencies-✓-success.svg" alt="Zero Deps"></a>
<a href="https://github.com/gitstq/MemVault-CLI"><img src="https://img.shields.io/badge/Tests-31/31_passed-brightgreen.svg" alt="Tests"></a>

---

## English

### 🎉 About

**MemVault-CLI** is a lightweight, zero-dependency terminal tool that provides **persistent context memory** for AI coding agents (Claude Code, Cursor, GitHub Copilot, Windsurf, Aider, etc.).

**The Problem**: Every time you start a new session with an AI coding agent, it starts from scratch — you have to repeatedly explain project context, coding conventions, architecture decisions, and domain knowledge. This wastes time and tokens.

**The Solution**: MemVault-CLI automatically collects your project's context files (README, CLAUDE.md, .cursorrules, source code, configs, etc.), builds a full-text search index using **TF-IDF + BM25 hybrid retrieval**, and lets you instantly query relevant context across sessions.

### ✨ Core Features

- 🔍 **TF-IDF + BM25 Hybrid Search** — Industry-proven text retrieval algorithms, no external dependencies
- 🌐 **Chinese & English Support** — Built-in CJK bigram tokenization with English word segmentation
- 🤖 **Multi-Agent Compatible** — Pre-configured profiles for Claude Code, Cursor, Copilot, Windsurf, Aider, and generic agents
- 📁 **Smart Context Collection** — Automatically scans and categorizes project files by type (context, config, source, docs, tests, etc.)
- 💾 **SQLite Local Storage** — All data stays on your machine, privacy-first, no cloud required
- 🎨 **Rich TUI Dashboard** — Beautiful terminal interface with color-coded memory cards, statistics, and progress bars
- ⚡ **Zero External Dependencies** — Pure Python standard library (sqlite3, math, json, re, collections, etc.)
- 📊 **Importance Scoring** — Automatic relevance scoring based on file type, context role, and content analysis
- 🏷️ **Smart Tagging** — Auto-generated tags by language, directory, and file category
- 📤 **Multi-Format Export** — Export memories as JSON or Markdown
- 🧹 **Auto Cleanup** — Expiration-based memory management

### 🚀 Quick Start

```bash
# Install
pip install .

# Or run directly
python -m memvault --help

# Initialize
memvault init

# Collect project context
memvault collect ./my-project

# Collect with specific agent
memvault collect ./my-project -a cursor

# Search memories
memvault search "authentication JWT token"

# Search within a project
memvault search "database schema" -p my_project_id

# View all projects
memvault list

# View project memories
memvault memories my_project_id

# View memory detail
memvault show 42

# Rebuild search index
memvault index --rebuild

# View statistics
memvault stats

# Export all memories
memvault export --format json -o memories.json
```

### 📖 Usage Guide

#### Collecting Context

MemVault automatically scans your project based on agent-specific configurations:

| Agent | Watched Files | Context Files |
|-------|--------------|---------------|
| Claude Code | `*.md`, `*.txt`, `*.json` | `CLAUDE.md`, `.claude/**` |
| Cursor | `*.md`, `*.txt`, `*.json`, `.cursorrules` | `.cursorrules`, `.cursor/**` |
| Copilot | `*.md`, `*.txt`, `*.yml` | `.github/copilot-instructions.md` |
| Windsurf | `*.md`, `*.txt`, `*.json` | `.windsurf/**` |
| Aider | `*.md`, `CONVENTIONS.md` | `CONVENTIONS.md` |

#### Smart Search

The hybrid search engine combines TF-IDF (term frequency-inverse document frequency) with BM25 (Best Matching 25) for optimal relevance ranking:

```bash
# Natural language search
memvault search "how to handle user authentication in the API"

# Project-scoped search
memvault search "error handling patterns" -p my_web_app

# JSON output for scripting
memvault search "database migration" --json | jq '.[0].content_preview'
```

#### Memory Management

```bash
# Add memory manually
memvault add -p my_project -t "Architecture Decision" -c "We chose PostgreSQL over MongoDB" --category context --tags "database,architecture" --importance 0.9

# Delete memory
memvault delete 42

# Export memories
memvault export --format markdown -o project_context.md
```

#### Configuration

```bash
# View current config
memvault config --show

# Get specific value
memvault config --get search_result_limit

# Set configuration
memvault config --set search_result_limit 50
```

### 💡 Design Philosophy

1. **Privacy First** — All data stored locally in SQLite, no network calls
2. **Zero Dependencies** — Pure Python standard library, works everywhere Python runs
3. **Agent Agnostic** — Works with any AI coding tool through flexible configuration
4. **Incremental Indexing** — Fast index updates, only re-indexes changed content
5. **Bilingual by Default** — First-class Chinese and English text processing

### 📦 Installation

```bash
# From source
git clone https://github.com/gitstq/MemVault-CLI.git
cd MemVault-CLI
pip install .

# Verify installation
memvault --version
```

**Requirements**: Python 3.8+

### 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### 📄 License

[MIT License](LICENSE)

---

## 简体中文

### 🎉 项目介绍

**MemVault-CLI** 是一款轻量级、零外部依赖的终端工具，为 AI 编程代理（Claude Code、Cursor、GitHub Copilot、Windsurf、Aider 等）提供**持久化上下文记忆**能力。

**痛点**：每次启动 AI 编程代理的新会话时，它都从零开始——你需要反复解释项目背景、编码规范、架构决策和领域知识，浪费大量时间和 Token。

**解决方案**：MemVault-CLI 自动采集项目的上下文文件（README、CLAUDE.md、.cursorrules、源代码、配置文件等），使用 **TF-IDF + BM25 混合检索** 构建全文搜索索引，让你可以跨会话即时查询相关上下文。

### ✨ 核心特性

- 🔍 **TF-IDF + BM25 混合检索** — 工业级文本检索算法，零外部依赖
- 🌐 **中英文双语支持** — 内置 CJK bigram 分词 + 英文单词分割
- 🤖 **多代理兼容** — 预置 Claude Code、Cursor、Copilot、Windsurf、Aider 等配置
- 📁 **智能上下文采集** — 自动扫描并按类型分类项目文件（上下文、配置、源码、文档、测试等）
- 💾 **SQLite 本地存储** — 所有数据存储在本地，隐私优先，无需云服务
- 🎨 **精美 TUI 仪表盘** — 彩色记忆卡片、统计图表、进度条等丰富终端界面
- ⚡ **零外部依赖** — 纯 Python 标准库实现（sqlite3、math、json、re 等）
- 📊 **重要性评分** — 基于文件类型、上下文角色和内容分析自动评分
- 🏷️ **智能标签** — 按语言、目录和文件分类自动生成标签
- 📤 **多格式导出** — 支持 JSON 和 Markdown 格式导出
- 🧹 **自动清理** — 基于过期时间的记忆管理

### 🚀 快速开始

```bash
# 安装
pip install .

# 或直接运行
python -m memvault --help

# 初始化
memvault init

# 采集项目上下文
memvault collect ./my-project

# 指定代理采集
memvault collect ./my-project -a cursor

# 搜索记忆
memvault search "用户认证 JWT 令牌"

# 在指定项目中搜索
memvault search "数据库表结构" -p my_project_id

# 查看所有项目
memvault list

# 查看项目记忆
memvault memories my_project_id

# 查看记忆详情
memvault show 42

# 重建搜索索引
memvault index --rebuild

# 查看统计信息
memvault stats

# 导出所有记忆
memvault export --format json -o memories.json
```

### 📖 详细使用指南

#### 上下文采集

MemVault 根据代理配置自动扫描项目：

| 代理 | 监控文件 | 上下文文件 |
|------|---------|-----------|
| Claude Code | `*.md`, `*.txt`, `*.json` | `CLAUDE.md`, `.claude/**` |
| Cursor | `*.md`, `*.txt`, `*.json`, `.cursorrules` | `.cursorrules`, `.cursor/**` |
| Copilot | `*.md`, `*.txt`, `*.yml` | `.github/copilot-instructions.md` |
| Windsurf | `*.md`, `*.txt`, `*.json` | `.windsurf/**` |
| Aider | `*.md`, `CONVENTIONS.md` | `CONVENTIONS.md` |

#### 智能搜索

混合搜索引擎结合 TF-IDF（词频-逆文档频率）和 BM25（最佳匹配25）实现最优相关性排序：

```bash
# 自然语言搜索
memvault search "如何在 API 中处理用户认证"

# 项目范围搜索
memvault search "错误处理模式" -p my_web_app

# JSON 输出用于脚本
memvault search "数据库迁移" --json | jq '.[0].content_preview'
```

#### 记忆管理

```bash
# 手动添加记忆
memvault add -p my_project -t "架构决策" -c "我们选择 PostgreSQL 而非 MongoDB" --category context --tags "数据库,架构" --importance 0.9

# 删除记忆
memvault delete 42

# 导出记忆
memvault export --format markdown -o project_context.md
```

### 💡 设计思路

1. **隐私优先** — 所有数据本地 SQLite 存储，无网络请求
2. **零依赖** — 纯 Python 标准库，随处可运行
3. **代理无关** — 通过灵活配置适配任何 AI 编程工具
4. **增量索引** — 快速索引更新，仅重新索引变更内容
5. **双语原生** — 中英文文本处理一等公民支持

### 📦 安装

```bash
# 从源码安装
git clone https://github.com/gitstq/MemVault-CLI.git
cd MemVault-CLI
pip install .

# 验证安装
memvault --version
```

**环境要求**：Python 3.8+

### 🤝 贡献指南

参见 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 📄 开源协议

[MIT License](LICENSE)

---

## 繁體中文

### 🎉 專案介紹

**MemVault-CLI** 是一款輕量級、零外部依賴的終端工具，為 AI 程式設計代理（Claude Code、Cursor、GitHub Copilot、Windsurf、Aider 等）提供**持久化上下文記憶**能力。

**痛點**：每次啟動 AI 程式設計代理的新工作階段時，它都從零開始——你需要反覆解釋專案背景、編碼規範、架構決策和領域知識，浪費大量時間和 Token。

**解決方案**：MemVault-CLI 自動採集專案的上下文檔案（README、CLAUDE.md、.cursorrules、原始碼、設定檔等），使用 **TF-IDF + BM25 混合檢索** 建構全文搜尋索引，讓你可以跨工作階段即時查詢相關上下文。

### ✨ 核心特性

- 🔍 **TF-IDF + BM25 混合檢索** — 工業級文字檢索演算法，零外部依賴
- 🌐 **中英文雙語支援** — 內建 CJK bigram 分詞 + 英文單詞分割
- 🤖 **多代理相容** — 預置 Claude Code、Cursor、Copilot、Windsurf、Aider 等設定
- 📁 **智慧上下文採集** — 自動掃描並按類型分類專案檔案
- 💾 **SQLite 本地儲存** — 所有資料儲存在本地，隱私優先，無需雲端服務
- 🎨 **精美 TUI 儀表板** — 彩色記憶卡片、統計圖表、進度條等豐富終端介面
- ⚡ **零外部依賴** — 純 Python 標準函式庫實作
- 📊 **重要性評分** — 基於檔案類型、上下文角色和內容分析自動評分
- 🏷️ **智慧標籤** — 按語言、目錄和檔案分類自動生成標籤
- 📤 **多格式匯出** — 支援 JSON 和 Markdown 格式匯出
- 🧹 **自動清理** — 基於過期時間的記憶管理

### 🚀 快速開始

```bash
# 安裝
pip install .

# 初始化
memvault init

# 採集專案上下文
memvault collect ./my-project

# 搜尋記憶
memvault search "使用者認證 JWT 令牌"

# 查看統計資訊
memvault stats

# 匯出所有記憶
memvault export --format json -o memories.json
```

### 📦 安裝

```bash
git clone https://github.com/gitstq/MemVault-CLI.git
cd MemVault-CLI
pip install .
```

**環境要求**：Python 3.8+

### 🤝 貢獻指南

參見 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 📄 開源協議

[MIT License](LICENSE)
