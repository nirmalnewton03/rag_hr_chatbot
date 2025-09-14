import os
from dotenv import load_dotenv
from typing import Dict, Any

# Load environment variables from .env file
load_dotenv()

def get_config() -> Dict[str, Any]:
    """Get configuration from environment variables with defaults"""
    return {
        # FastAPI settings
        "FASTAPI_HOST": os.getenv("FASTAPI_HOST", "0.0.0.0"),
        "FASTAPI_PORT": int(os.getenv("FASTAPI_PORT", "8000")),
        "FASTAPI_RELOAD": os.getenv("FASTAPI_RELOAD", "true").lower() == "true",
        
        # Streamlit settings
        "STREAMLIT_PORT": int(os.getenv("STREAMLIT_PORT", "8501")),
        
        # API settings
        "API_RATE_LIMIT": os.getenv("API_RATE_LIMIT", "5/minute"),
        
        # Model settings
        "EMBEDDING_MODEL": os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
        "LLM_MODEL": os.getenv("LLM_MODEL", "llama-3.3-70b-versatile"),
        
        # Cache settings
        "CACHE_ENABLED": os.getenv("CACHE_ENABLED", "true").lower() == "true",
        "CACHE_TTL": int(os.getenv("CACHE_TTL", "3600")),  # Time in seconds
        
        # File paths
        "HR_POLICY_CHUNKS": os.getenv("HR_POLICY_CHUNKS", "hr_policy_chunks.json"),
        "FAISS_INDEX": os.getenv("FAISS_INDEX", "faiss_index.bin"),
        
        # API keys
        "GROQ_API_KEY": os.getenv("GROQ_API_KEY"),
    }

# Validate required configuration
def validate_config(config: Dict[str, Any]) -> None:
    """Validate required configuration values"""
    required_keys = ["GROQ_API_KEY"]
    missing_keys = [key for key in required_keys if not config.get(key)]
    if missing_keys:
        raise ValueError(f"Missing required configuration: {', '.join(missing_keys)}")

# Get and validate configuration
config = get_config()
validate_config(config)