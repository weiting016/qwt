# Typing-Flow

一个英语学习、打字练习工具。导入 EPUB/TXT 书籍后逐句打字练习，支持实时单词释义和音标查询。

## 功能

- **书籍导入** — 上传 EPUB 或 TXT 文件，自动解析为章节和句子
- **打字练习** — 逐句打字，实时比对正确性
- **单词查询** — 鼠标悬停/点击查看单词释义、音标
- **难度分级** — 基于 ECDICT 词典标记基础/进阶词汇

## 快速开始

### 前置要求

- Python 3.10+
- Node.js 18+（含 npm）

### 安装与启动

```bash
# 1. 安装 Python 依赖
pip install -r requirements.txt

# 2. 安装前端依赖
cd frontend && npm install && cd ..

# 3. 准备字典数据库（首次运行需要）
python3 scripts/_setup_ecdict.py

# 4. 启动
bash start.sh
```

启动后访问 http://localhost:38914

### 手动启动

```bash
# 后端（端口 9933）
python3 backend/main.py

# 前端（端口 38914）
cd frontend && npm run dev
```

## 项目结构

```
typewriter/
├── backend/           # FastAPI 后端
│   ├── main.py        # 入口，启动 uvicorn
│   ├── models.py      # Pydantic 数据模型
│   └── routers/       # API 路由（书籍、字典、上传）
├── frontend/          # Vue 3 前端（Vite）
│   └── src/           # 组件、路由、状态管理
├── assets/            # 解析后的书籍数据（JSON）
├── books/             # 原始书籍文件
├── database/          # ECDICT 字典数据库
├── scripts/           # 工具脚本
│   ├── parse_epub.py  # EPUB 解析
│   ├── parse_txt.py   # TXT 解析
│   └── _setup_ecdict.py  # 字典数据库初始化
├── start.sh           # 一键启动脚本
└── requirements.txt   # Python 依赖
```

## 端口配置

| 服务   | 端口   |
|--------|--------|
| 前端   | 38914  |
| 后端   | 9933   |

前端通过 Vite proxy 将 `/api` 请求转发到后端。

## 字典数据

项目使用 [ECDICT](https://github.com/skywind3000/ECDICT) 词典提供单词释义。首次使用需要将 `ecdict.db` 放到 `database/` 目录，然后运行初始化脚本：

```bash
python3 scripts/_setup_ecdict.py
```
