# 政务服务问答系统

一个基于RAG（检索增强生成）技术的智能政务服务问答系统，支持多轮对话记忆功能。

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-green.svg)](https://fastapi.tiangolo.com/)
[![Gradio](https://img.shields.io/badge/Gradio-4.44.1-orange.svg)](https://gradio.app/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 功能

- **智能问答**: 基于本地知识库的精准问答服务
- **多轮对话**: 支持会话记忆，提供连贯的对话体验
- **本地部署**: 完全本地化部署，保护数据隐私
- **实时状态**: 实时监控后端服务状态
- **Web界面**: 基于Gradio的现代化Web界面
- **API服务**: 提供RESTful API接口

## 项目结构

```
├── backend/                 # 后端
│   ├── api.py              # API服务
│   ├── chat_engine.py      # 聊天引擎
│   ├── history.py          # 历史记录
│   ├── schemas.py          # 数据模型
│   └── config.py           # 配置
├── frontend.py             # 前端界面
├── main.py                 # 启动入口
└── faiss_index/           # 向量索引
```

## 技术栈

- 后端：FastAPI + Uvicorn
- 前端：Gradio
- 向量数据库：FAISS
- 嵌入模型：Sentence Transformers
- 大语言模型：DeepSeek API
- 文档处理：PyPDF + LangChain

## 安装

### 环境要求

- Python 3.8+
- 至少4GB内存
- 支持CUDA的GPU（可选，用于加速）

### 安装步骤

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 配置

1. 检查 `backend/config.py` 中的路径设置
2. 下载嵌入模型：
   ```bash
   python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-zh-v1.5')"
   ```
3. 将PDF文档放入数据目录

### 启动

```bash
# 启动完整系统
python main.py

# 控制台模式
python main.py console
```

## 使用

### Web界面

1. 打开浏览器访问 `http://localhost:7860`
2. 系统会自动检查后端服务状态
3. 在输入框中输入政务服务相关问题
4. 系统会基于知识库提供精准回答
5. 支持多轮对话，系统会记住对话历史

### API接口

```bash
# 健康检查
curl http://localhost:8890/health

# 创建会话
curl -X POST http://localhost:8890/session/create

# 发送查询
curl -X POST http://localhost:8890/chat \
  -H "Content-Type: application/json" \
  -d '{"user_input": "如何办理身份证？", "session_id": "your_session_id"}'
```

## 配置

配置在 `backend/config.py` 中：

| 配置项 | 说明 | 当前值                           |
|--------|------|-------------------------------|
| `DATA_DIR` | 知识库文档目录 | `./data`                      |
| `EMBEDDING_MODEL_PATH` | 嵌入模型路径 | `./model`                     |
| `DEEPSEEK_API_KEY` | DeepSeek API密钥 | 已配置                           |
| `DEEPSEEK_BASE_URL` | DeepSeek API地址 | `https://api.deepseek.com/v1` |
| `HOST` | 服务器监听地址 | `0.0.0.0`                     |
| `PORT` | 服务器端口 | `8890`                        |
| `LOG_LEVEL` | 日志级别 | `INFO`                        |

**如需修改配置**：
1. 直接编辑 `backend/config.py` 文件
2. 修改相应的配置值
3. 重启服务即可生效

## 常见问题

1. **索引加载失败**
   - 删除 `faiss_index/` 目录重新构建
   - 检查模型文件是否存在

2. **前端连接失败**
   - 确认后端服务已启动
   - 检查防火墙设置


## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 免责声明

- 本系统仅供学习和研究使用
- 请确保遵守相关法律法规
- 上传的文档请确保不包含敏感信息
- 使用本系统产生的任何后果由使用者自行承担

---

**Star ⭐ 如果这个项目对您有帮助，请给个Star支持一下！** 