import os
import hashlib
import logging
from typing import List
from langchain_community.document_loaders import PyPDFLoader, UnstructuredWordDocumentLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore
from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
from qdrant_client import QdrantClient
from config import INPUT_FOLDER, STORAGE_FOLDER, COLLECTION_NAME, EMBEDDING_MODEL, QDRANT_MODE, QDRANT_URL, QDRANT_API_KEY

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def calculate_file_hash(file_path: str) -> str:
    """Calculate MD5 hash of a file to detect changes."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def get_loader(file_path: str):
    """Return appropriate loader based on file extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return PyPDFLoader(file_path)
    elif ext in ['.doc', '.docx']:
        return UnstructuredWordDocumentLoader(file_path)
    elif ext == '.txt':
        return TextLoader(file_path, encoding='utf-8')
    else:
        return None

def process_files():
    """Main function to scan, load, and ingest documents."""
    # Initialize components
    embeddings = FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
    
    # Initialize Qdrant Client (support path or url)
    if QDRANT_MODE == "url":
        client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
        logger.info(f"Connecting to Qdrant at {QDRANT_URL}")
    else:
        client = QdrantClient(path=STORAGE_FOLDER)
        logger.info(f"Using local Qdrant storage at {STORAGE_FOLDER}")

    # Ensure collection exists
    if not client.collection_exists(COLLECTION_NAME):
        from qdrant_client.http import models as rest_models
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=rest_models.VectorParams(
                size=384,  # bge-small-en-v1.5 embedding size
                distance=rest_models.Distance.COSINE,
            ),
        )
        logger.info(f"Created collection: {COLLECTION_NAME}")

    # Setup Vector Store
    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
    )

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True,
    )

    processed_files_log = os.path.join(STORAGE_FOLDER, "processed_files.txt")
    processed_hashes = {}
    
    if os.path.exists(processed_files_log):
        with open(processed_files_log, "r") as f:
            for line in f:
                if ":" in line:
                    fname, fhash = line.strip().split(":", 1)
                    processed_hashes[fname] = fhash

    new_hashes = processed_hashes.copy()
    files_to_process = []

    for filename in os.listdir(INPUT_FOLDER):
        file_path = os.path.join(INPUT_FOLDER, filename)
        if os.path.isfile(file_path):
            current_hash = calculate_file_hash(file_path)
            if processed_hashes.get(filename) != current_hash:
                files_to_process.append((filename, file_path, current_hash))

    if not files_to_process:
        logger.info("No new or modified files found.")
        return

    for filename, file_path, current_hash in files_to_process:
        logger.info(f"Processing: {filename}")
        loader = get_loader(file_path)
        if not loader:
            logger.warning(f"Unsupported file type: {filename}")
            continue

        try:
            documents = loader.load()
            chunks = text_splitter.split_documents(documents)
            
            # Add metadata for the AI agent
            for chunk in chunks:
                chunk.metadata["source_file"] = filename
                chunk.metadata["file_hash"] = current_hash

            vector_store.add_documents(chunks)
            new_hashes[filename] = current_hash
            logger.info(f"Successfully ingested {len(chunks)} chunks from {filename}")
        except Exception as e:
            logger.error(f"Error processing {filename}: {str(e)}")

    # Update processed files log
    with open(processed_files_log, "w") as f:
        for fname, fhash in new_hashes.items():
            f.write(f"{fname}:{fhash}\n")

if __name__ == "__main__":
    process_files()
