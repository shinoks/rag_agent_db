import os
from dotenv import load_dotenv

load_dotenv()

# Folder settings
INPUT_FOLDER = os.getenv("INPUT_FOLDER", "data")
STORAGE_FOLDER = os.getenv("STORAGE_FOLDER", "qdrant_storage")

# Qdrant settings
# MODE can be "path" (local disk) or "url" (remote/standalone instance)
QDRANT_MODE = os.getenv("QDRANT_MODE", "path") 
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", None)
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "documents")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

# Ollama settings
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Ensure folders exist
os.makedirs(INPUT_FOLDER, exist_ok=True)
os.makedirs(STORAGE_FOLDER, exist_ok=True)
