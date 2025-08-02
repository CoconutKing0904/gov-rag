import os
import glob
import logging
import requests
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from sentence_transformers import SentenceTransformer
from backend.history import add_to_memory, get_session_memory

from backend.config import DATA_DIR, EMBEDDING_MODEL_PATH, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, FAISS_INDEX_DIR

logger = logging.getLogger(__name__)


class LocalEmbeddingsWrapper:
    def __init__(self, model_path):
        logger.info(f"正在加载本地嵌入模型: {model_path}")
        self.model = SentenceTransformer(model_path)
        self.dimension = self.model.get_sentence_embedding_dimension()
        logger.info(f"嵌入模型已加载，维度: {self.dimension}")

    def __call__(self, text: str):
        return self.embed_query(text)

    def embed_documents(self, texts):
        return self.model.encode(texts).tolist()

    def embed_query(self, text):
        return self.model.encode([text])[0].tolist()


vector_db = None
embeddings = None


def rebuild_faiss_index():
    all_docs = []
    for pdf_path in glob.glob(os.path.join(DATA_DIR, "*.pdf")):
        loader = PyPDFLoader(pdf_path)
        pdf_docs = loader.load()
        all_docs.extend(pdf_docs)
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80, length_function=len)
    chunks = text_splitter.split_documents(all_docs)
    db = FAISS.from_documents(chunks, embeddings)
    os.makedirs(FAISS_INDEX_DIR, exist_ok=True)
    db.save_local(FAISS_INDEX_DIR)
    logger.info("FAISS索引已重建并保存！")
    return db


async def initialize_system():
    global vector_db, embeddings
    try:
        logger.info("加载嵌入模型...")
        embedding_path = os.path.abspath(EMBEDDING_MODEL_PATH)
        embeddings = LocalEmbeddingsWrapper(embedding_path)

        if os.path.exists(FAISS_INDEX_DIR) and os.path.exists(os.path.join(FAISS_INDEX_DIR, "index.faiss")):
            try:
                logger.info("检测到本地FAISS索引，正在加载...")
                vector_db = FAISS.load_local(FAISS_INDEX_DIR, embeddings)
                _ = vector_db.similarity_search("测试", k=1)  # 测试索引有效性
                logger.info("FAISS索引加载完成！")
            except Exception as e:
                logger.warning(f"FAISS索引加载失败，重建中: {e}")
                vector_db = rebuild_faiss_index()
        else:
            logger.info("未检测到本地FAISS索引，开始构建...")
            vector_db = rebuild_faiss_index()

        logger.info("系统初始化完成！")
    except Exception as e:
        logger.error(f"系统初始化失败: {e}")
        raise e


def rag_query_with_memory(question: str, session_id: str = None, max_length=4096):
    """带记忆的RAG查询"""
    if not vector_db:
        raise RuntimeError("vector_db尚未初始化")

    relevant_docs = vector_db.similarity_search(question, k=3)
    context = "\n".join([doc.page_content for doc in relevant_docs])

    conversation_history = ""
    if session_id:
        memory = get_session_memory(session_id)
        messages = memory.chat_memory.messages
        if messages:
            history_parts = []
            for i in range(0, len(messages), 2):
                if i + 1 < len(messages):
                    history_parts.append(f"用户: {messages[i].content}")
                    history_parts.append(f"助手: {messages[i + 1].content}")
            conversation_history = "\n".join(history_parts[-6:])

    if conversation_history:
        prompt = f"""你是政务服务领域的智能小助手，需根据对话上下文精准响应咨询。服务范围包括：政策解读、办事指南、材料查询等高频政务场景。

[对话历史]
{conversation_history}

[政务材料]
{context}

[当前问题]
{question}

[多跳推理要求]
1. 请分步推理，逐条分析每个政务材料片段与问题的关系，找出关键信息；
2. 如需整合多个片段信息，请明确每一步的推理过程，并在最终结论中综合说明；
3. 回答需信息精准，引用最新政策文件，标注办理依据；
4. 流程细化，分步骤说明；
5. 主动提示关联业务；
6. 考虑对话历史，保持回答的连贯性。

[回答]："""
    else:
        prompt = f"""你是政务服务领域的智能小助手，需根据对话上下文精准响应咨询。服务范围包括：政策解读、办事指南、材料查询等高频政务场景。请根据用户提问的上下文信息，直接回答政务相关问题：

[政务材料]
{context}

[问题]
{question}

[多跳推理要求]
1. 请分步推理，逐条分析每个政务材料片段与问题的关系，找出关键信息；
2. 如需整合多个片段信息，请明确每一步的推理过程，并在最终结论中综合说明；
3. 回答需信息精准，引用最新政策文件，标注办理依据；
4. 流程细化，分步骤说明；
5. 主动提示关联业务。

[回答]："""

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 500,
        "temperature": 0.6
    }
    try:
        response = requests.post(f"{DEEPSEEK_BASE_URL}/chat/completions", json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"]["content"].strip()

        if session_id:
            add_to_memory(session_id, question, answer)

        return answer
    except Exception as e:
        logger.error(f"DeepSeek API 调用失败: {e}")
        error_msg = "[DeepSeek API 调用失败] " + str(e)
        if session_id:
            add_to_memory(session_id, question, error_msg)
        return error_msg


def rag_query(question: str, max_length=4096):
    if not vector_db:
        raise RuntimeError("vector_db尚未初始化")

    relevant_docs = vector_db.similarity_search(question, k=3)
    context = "\n".join([doc.page_content for doc in relevant_docs])

    prompt = f"""你是政务服务领域的智能小助手，需根据对话上下文精准响应咨询。服务范围包括：政策解读、办事指南、材料查询等高频政务场景。请根据用户提问的上下文信息，直接回答政务相关问题：

[政务材料]
{context}

[问题]
{question}

[多跳推理要求]
1. 请分步推理，逐条分析每个政务材料片段与问题的关系，找出关键信息；
2. 如需整合多个片段信息，请明确每一步的推理过程，并在最终结论中综合说明；
3. 回答需信息精准，引用最新政策文件，标注办理依据；
4. 流程细化，分步骤说明；
5. 主动提示关联业务。

[回答]："""

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 500,
        "temperature": 0.6
    }
    try:
        response = requests.post(f"{DEEPSEEK_BASE_URL}/chat/completions", json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error(f"DeepSeek API 调用失败: {e}")
        return "[DeepSeek API 调用失败] " + str(e)
