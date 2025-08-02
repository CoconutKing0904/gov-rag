import os
import torch
from pathlib import Path

# 获取项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 数据目录配置
# 将您的PDF文档放在此目录下
DATA_DIR = "./data"

# 嵌入模型路径
# 可以使用本地模型或从HuggingFace下载
EMBEDDING_MODEL_PATH = "./model"

# DeepSeek API配置
# 请从 https://platform.deepseek.com/ 获取您的API密钥
DEEPSEEK_API_KEY = "***"
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"

# FAISS索引存放路径（相对路径）
FAISS_INDEX_DIR = str(PROJECT_ROOT / "faiss_index")

# 设备：cuda或cpu
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# 服务器配置
HOST = "0.0.0.0"
PORT = 8890

# 日志配置
LOG_LEVEL = "INFO"

def validate_config():
    """验证配置是否完整"""
    missing_configs = []
    
    if not os.path.exists(DATA_DIR):
        missing_configs.append(f"数据目录不存在: {DATA_DIR}")
    
    # 检查嵌入模型 - 允许使用HuggingFace Hub模型
    if not os.path.exists(EMBEDDING_MODEL_PATH):
        # 尝试使用HuggingFace Hub模型
        try:
            from sentence_transformers import SentenceTransformer
            # 如果路径不存在，尝试使用HuggingFace Hub
            if not os.path.exists(EMBEDDING_MODEL_PATH):
                print(f"⚠️  本地模型路径不存在: {EMBEDDING_MODEL_PATH}")
                print("   将尝试从HuggingFace Hub下载模型...")
                # 这里不报错，让系统在运行时自动下载
        except ImportError:
            missing_configs.append("sentence_transformers 库未安装")
    
    if not DEEPSEEK_API_KEY:
        missing_configs.append("DeepSeek API密钥未设置 (DEEPSEEK_API_KEY)")
    
    if missing_configs:
        print("⚠️  配置验证失败:")
        for config in missing_configs:
            print(f"   - {config}")
        print("\n请检查配置文件并正确设置路径。")
        return False
    
    return True
