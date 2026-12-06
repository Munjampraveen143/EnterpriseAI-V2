
import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://localhost:11434"
)

CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL", "llama3.2"
)

EMBED_MODEL = os.getenv(
    "OLLAMA_EMBED_MODEL", "nomic-embed-text"
)

QDRANT_PATH = os.getenv(
    "QDRANT_PATH", "./data/qdrant"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL", "sqlite:///./data/enterprise.db"
)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY must be configured")
