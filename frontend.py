import gradio as gr
import requests
import time
import uuid

# ===== 配置常量 =====
BACKEND_URL = "http://127.0.0.1:8890"
STATUS_CHECK_INTERVAL = 5  # 状态检查间隔(秒)
REQUEST_TIMEOUT = 180  # 请求超时时间(秒)
MAX_LENGTH = 4096  # 最大生成长度

# ===== 全局状态 =====
initial_status_message = "正在检查后端服务状态..."
current_session_id = None  # 当前会话ID

# ===== 后端服务状态检查 =====
def check_backend_status(status_component: gr.Textbox):
    """
    持续检查后端服务状态，并直接更新Gradio界面组件。
    """
    while True:
        message = ""
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=2)
            if response.status_code == 200:
                data = response.json()
                model_provider = data.get('model', '未知模型')
                device = data.get('device', '未知设备')
                message = f"后端服务正常 ✔ | 模型: {model_provider} | 设备: {device}"
            else:
                message = f"后端服务异常 ❌ | 状态码: {response.status_code}"
        except requests.exceptions.RequestException as e:
            message = f"后端连接失败 ❌ | 错误: {e.__class__.__name__}"

        yield {status_component: gr.update(value=message)}
        time.sleep(STATUS_CHECK_INTERVAL)

# ===== 会话管理函数 =====
def create_new_session():
    """创建新的会话"""
    global current_session_id
    try:
        response = requests.post(f"{BACKEND_URL}/session/create", timeout=10)
        if response.status_code == 200:
            data = response.json()
            current_session_id = data["session_id"]
            return f"新会话已创建: {current_session_id[:8]}...", current_session_id
        else:
            return f"创建会话失败: {response.status_code}", None
    except Exception as e:
        return f"创建会话出错: {str(e)}", None

def get_session_info():
    """获取当前会话信息"""
    global current_session_id
    if not current_session_id:
        return "未创建会话", "无"
    
    try:
        response = requests.get(f"{BACKEND_URL}/session/{current_session_id}/history", timeout=10)
        if response.status_code == 200:
            data = response.json()
            message_count = data.get("message_count", 0)
            return f"当前会话: {current_session_id[:8]}... | 对话轮数: {message_count}", current_session_id
        else:
            return f"获取会话信息失败: {response.status_code}", current_session_id
    except Exception as e:
        return f"获取会话信息出错: {str(e)}", current_session_id

def clear_current_session():
    """清除当前会话"""
    global current_session_id
    if current_session_id:
        try:
            response = requests.delete(f"{BACKEND_URL}/session/{current_session_id}", timeout=10)
            if response.status_code == 200:
                current_session_id = None
                return "会话已清除", None, []
            else:
                return f"清除会话失败: {response.status_code}", current_session_id, []
        except Exception as e:
            return f"清除会话出错: {str(e)}", current_session_id, []
    return "无会话可清除", None, []

# ===== 核心功能函数 =====
def process_query_with_memory(question, history, session_info):
    """带记忆的查询处理"""
    global current_session_id
    start_time = time.time()

    if not question or not question.strip():
        return "", history, "请输入有效问题后提交", session_info

    # 如果没有会话，创建一个新的
    if not current_session_id:
        session_msg, session_id = create_new_session()
        if session_id:
            current_session_id = session_id
            session_info = f"当前会话: {current_session_id[:8]}... | 对话轮数: 0"
        else:
            return "", history, "创建会话失败", session_info

    history.append((question, None))

    try:
        # 使用带记忆的聊天接口
        response = requests.post(
            f"{BACKEND_URL}/chat",
            json={
                "user_input": question,
                "session_id": current_session_id
            },
            timeout=REQUEST_TIMEOUT,
            stream=False
        )
        response_time = time.time() - start_time

        if response.status_code == 200:
            try:
                data = response.json()
                if data.get("success"):
                    answer = data.get("response", "未能获取回答内容。")
                    history[-1] = (question, answer)
                    
                    # 更新会话信息
                    session_msg, _ = get_session_info()
                    return "", history, f"{response_time:.2f}秒", session_msg
                else:
                    error_msg = data.get('error_message', '未知错误')
                    history[-1] = (question, f"系统错误: {error_msg}")
                    return "", history, "0.00秒", session_info
            except requests.exceptions.JSONDecodeError:
                history[-1] = (question, "错误: 无法解析后端返回的JSON数据。")
                return "", history, "0.00秒", session_info
        else:
            error_msg = f"API错误: {response.status_code} - {response.text}"
            history[-1] = (question, error_msg)
            return "", history, "0.00秒", session_info

    except requests.exceptions.RequestException as e:
        history[-1] = (question, f"连接后端时发生错误: {e.__class__.__name__}")
        return "", history, "0.00秒", session_info

# 保留原有的process_query函数以保持向后兼容
def process_query(question, history):
    start_time = time.time()

    if not question or not question.strip():
        return "", history, "请输入有效问题后提交"

    history.append((question, None))

    try:
        response = requests.post(
            f"{BACKEND_URL}/query",
            json={"question": question, "max_length": MAX_LENGTH},
            timeout=REQUEST_TIMEOUT,
            stream=False
        )
        response_time = time.time() - start_time

        if response.status_code == 200:
            try:
                data = response.json()
                if data.get("success"):
                    answer = data.get("answer", "未能获取回答内容。")
                    history[-1] = (question, answer)
                    return "", history, f"{response_time:.2f}秒"
                else:
                    error_msg = data.get('error_message', '未知错误')
                    history[-1] = (question, f"系统错误: {error_msg}")
                    return "", history, "0.00秒"
            except requests.exceptions.JSONDecodeError:
                history[-1] = (question, "错误: 无法解析后端返回的JSON数据。")
                return "", history, "0.00秒"
        else:
            error_msg = f"API错误: {response.status_code} - {response.text}"
            history[-1] = (question, error_msg)
            return "", history, "0.00秒"

    except requests.exceptions.RequestException as e:
        history[-1] = (question, f"连接后端时发生错误: {e.__class__.__name__}")
        return "", history, "0.00秒"

# ===== 界面构建 =====
def create_interface():
    css = """
    .title-header {
        text-align: center; padding: 20px 0; 
        background: linear-gradient(135deg, #1a5da1, #0d3c6c); 
        color: white; border-radius: 8px; margin-bottom: 20px;
    }
    .title-header h1, .title-header p { color: white !important; margin: 0; }
    .chat-container { height: calc(100vh - 400px); min-height: 450px; }
    .input-container { position: sticky; bottom: 0; background: white; padding-top: 10px; }
    .submit-btn { 
        background: linear-gradient(135deg, #1a5da1, #0d3c6c)!important; 
        color: white !important; 
    }
    .hot-topic-btn { background-color: #f0f7ff; border: 1px solid #1a5da1; }
    .session-info {
        background: linear-gradient(135deg, #e8f4fd, #d1e7dd);
        border: 1px solid #1a5da1;
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 14px;
        color: #1a5da1;
    }
    .memory-badge {
        background: linear-gradient(135deg, #28a745, #20c997);
        color: white;
        padding: 4px 8px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: bold;
    }
    """

    with gr.Blocks(title="政务服务智能问答系统", css=css) as demo:
        gr.HTML("""
        <div class="title-header">
            <h1>政务服务智能问答系统 <span class="memory-badge">记忆版</span></h1>
            <p>基于RAG架构的政务知识智能助手 - 支持多轮对话记忆</p>
        </div>
        """)

        with gr.Row():
            status_display = gr.Textbox(
                label="系统状态",
                value=initial_status_message,
                interactive=False,
                scale=4
            )
            session_info_display = gr.Textbox(
                label="会话状态",
                value="未创建会话",
                interactive=False,
                scale=3,
                elem_classes="session-info"
            )

        with gr.Row():
            create_session_btn = gr.Button("🆕 创建新会话", variant="secondary", scale=1)
            clear_session_btn = gr.Button("🗑️ 清除会话", variant="secondary", scale=1)
            refresh_session_btn = gr.Button("🔄 刷新会话信息", variant="secondary", scale=1)

        chat_history = gr.Chatbot(label="对话历史", elem_classes="chat-container", bubble_full_width=False)

        with gr.Row(equal_height=True):
            response_time_display = gr.Textbox(label="响应时间", value="0.00秒", interactive=False, scale=1)
            clear_btn = gr.Button("清空对话", variant="secondary", scale=0)

        with gr.Column(elem_classes="input-container"):
            user_input = gr.Textbox(placeholder="请输入政务服务相关问题...", label="问题输入", lines=3, show_label=False)
            submit_btn = gr.Button("提交咨询", elem_classes="submit-btn", variant="primary")

        gr.Markdown("### ✨ 热门服务（点击可直接提问）")
        with gr.Row():
            topics = ["营业执照办理流程", "如何进行高新公司认定", "社保如何缴纳", "查询最新落户政策"]
            for topic in topics:
                btn = gr.Button(topic, size="sm", elem_classes="hot-topic-btn")
                btn.click(fn=lambda t=topic: t, inputs=[], outputs=user_input)

        # 事件绑定
        demo.load(check_backend_status, inputs=[status_display], outputs=[status_display])

        # 会话管理事件
        create_session_btn.click(
            create_new_session,
            inputs=[],
            outputs=[session_info_display]
        )

        clear_session_btn.click(
            clear_current_session,
            inputs=[],
            outputs=[session_info_display, session_info_display, chat_history]
        )

        refresh_session_btn.click(
            get_session_info,
            inputs=[],
            outputs=[session_info_display]
        )

        # 聊天事件
        submit_btn.click(
            process_query_with_memory,
            [user_input, chat_history, session_info_display],
            [user_input, chat_history, response_time_display, session_info_display],
            api_name="process_query"
        )
        user_input.submit(
            process_query_with_memory,
            [user_input, chat_history, session_info_display],
            [user_input, chat_history, response_time_display, session_info_display],
            api_name="process_query_enter"
        )

        clear_btn.click(
            lambda: (None, [], "0.00秒", "未创建会话"), 
            None, 
            [user_input, chat_history, response_time_display, session_info_display]
        )

    return demo

# ===== 主程序入口 =====
if __name__ == "__main__":
    app_interface = create_interface()
    app_interface.queue().launch(
        server_name="0.0.0.0",
        server_port=7860,
        inbrowser=True,
        share=False  # 本地用 False，如果你需要公网访问改成 True
    )
