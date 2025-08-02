import sys
import asyncio
import uvicorn
from backend.api import app, initialize_system, run_console_mode
from backend.config import HOST, PORT, validate_config

if __name__ == "__main__":
    # 验证配置
    if not validate_config():
        print("❌ 配置验证失败，请检查环境变量设置")
        sys.exit(1)
    
    if len(sys.argv) > 1 and sys.argv[1] == "console":
        # 运行控制台模式
        asyncio.run(initialize_system())
        run_console_mode()
    else:
        # 运行API服务，reload支持需要传入字符串形式的app路径
        print(f"启动服务器: http://{HOST}:{PORT}")
        uvicorn.run("backend.api:app", host=HOST, port=PORT, reload=True)
