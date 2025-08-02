from langchain.memory import ConversationBufferMemory
from typing import Dict, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

session_memories: Dict[str, ConversationBufferMemory] = {}

def create_session() -> str:
    import uuid
    session_id = str(uuid.uuid4())
    session_memories[session_id] = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
    logger.info(f"创建新会话: {session_id}")
    return session_id

def get_session_memory(session_id: str) -> ConversationBufferMemory:
    if session_id not in session_memories:
        session_memories[session_id] = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
        logger.info(f"为会话 {session_id} 创建新记忆")
    return session_memories[session_id]

def add_to_memory(session_id: str, user_input: str, ai_response: str):
    memory = get_session_memory(session_id)
    memory.chat_memory.add_user_message(user_input)
    memory.chat_memory.add_ai_message(ai_response)
    logger.info(f"已添加对话到会话 {session_id} 的记忆中")

def get_conversation_history(session_id: str) -> List[Dict]:
    memory = get_session_memory(session_id)
    messages = memory.chat_memory.messages
    history = []
    for i in range(0, len(messages), 2):
        if i + 1 < len(messages):
            history.append({
                "user": messages[i].content,
                "assistant": messages[i + 1].content,
                "timestamp": datetime.now().isoformat()
            })
    return history

def clear_session_memory(session_id: str):
    if session_id in session_memories:
        del session_memories[session_id]
        logger.info(f"已清除会话 {session_id} 的记忆")
