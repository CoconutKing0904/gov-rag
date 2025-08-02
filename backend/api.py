from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
import time
import uvicorn
import logging

from backend.schemas import QueryRequest, ChatRequest, SessionResponse
from backend.chat_engine import initialize_system, rag_query_with_memory, rag_query
from backend.history import create_session, get_conversation_history, clear_session_memory

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_system()
    yield
    logger.info("系统关闭")


app = FastAPI(title="政务服务问答系统", lifespan=lifespan)


@app.post("/query")
async def query_service(request: QueryRequest):
    from backend.chat_engine import vector_db  # 动态导入，避免初始化顺序问题
    if not vector_db:
        raise HTTPException(status_code=503, detail="系统尚未初始化完成")
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        start_time = time.time()
        max_len = request.max_length or 4096

        if request.session_id:
            answer = rag_query_with_memory(request.question, request.session_id, max_len)
        else:
            answer = rag_query(request.question, max_len)

        latency = time.time() - start_time
        return {"answer": answer, "response_time": round(latency, 2), "success": True}
    except Exception as e:
        logger.error(f"查询失败: {e}")
        return {"answer": "", "response_time": 0, "success": False, "error_message": str(e)}


@app.post("/chat")
async def chat_service(request: ChatRequest):
    from backend.chat_engine import vector_db
    if not vector_db:
        raise HTTPException(status_code=503, detail="系统尚未初始化完成")
    if not request.user_input.strip():
        raise HTTPException(status_code=400, detail="用户输入不能为空")

    try:
        start_time = time.time()

        session_id = request.session_id or create_session()
        response = rag_query_with_memory(request.user_input, session_id)

        latency = time.time() - start_time

        return {
            "response": response,
            "session_id": session_id,
            "response_time": round(latency, 2),
            "success": True
        }
    except Exception as e:
        logger.error(f"聊天失败: {e}")
        return {
            "response": "",
            "session_id": request.session_id,
            "response_time": 0,
            "success": False,
            "error_message": str(e)
        }


@app.post("/session/create")
async def create_new_session():
    session_id = create_session()
    return SessionResponse(session_id=session_id, message="新会话已创建")


@app.get("/session/{session_id}/history")
async def get_session_history(session_id: str):
    try:
        history = get_conversation_history(session_id)
        return {
            "session_id": session_id,
            "history": history,
            "message_count": len(history),
            "success": True
        }
    except Exception as e:
        logger.error(f"获取会话历史失败: {e}")
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    try:
        clear_session_memory(session_id)
        return {
            "session_id": session_id,
            "message": "会话已删除",
            "success": True
        }
    except Exception as e:
        logger.error(f"删除会话失败: {e}")
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"会话 {session_id} 不存在")


@app.get("/sessions")
async def list_sessions():
    from backend.history import session_memories
    sessions = list(session_memories.keys())
    return {
        "active_sessions": sessions,
        "session_count": len(sessions),
        "success": True
    }


@app.get("/health")
async def health_check():
    from backend.config import DATA_DIR, DEVICE
    return {"status": "running", "model": os.path.basename(DATA_DIR), "device": DEVICE}


def run_console_mode():
    import asyncio
    from backend.history import create_session
    print("政务服务问答系统已启动（输入exit退出）")
    session_id = create_session()
    print(f"会话ID: {session_id}")
    from backend.chat_engine import rag_query_with_memory
    while True:
        question = input("\n市民咨询: ")
        if question.lower() in ["exit", "quit"]:
            break
        import time
        start_time = time.time()
        answer = rag_query_with_memory(question, session_id)
        latency = time.time() - start_time
        print(f"\n政务助手: {answer}")
        print(f"【响应时间: {latency:.2f}秒】")


if __name__ == "__main__":
    import sys
    import uvicorn
    import asyncio

    if len(sys.argv) > 1 and sys.argv[1] == "console":
        asyncio.run(initialize_system())
        run_console_mode()
    else:
        print("启动政务服务问答API服务...")
        uvicorn.run("backend.api:app", host="0.0.0.0", port=8888, reload=False, workers=1)
