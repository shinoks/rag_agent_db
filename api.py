import os
import shutil
import logging
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from qdrant_client import QdrantClient
from qdrant_client.http import models as rest_models
from langchain_ollama import ChatOllama
from langchain_qdrant import QdrantVectorStore
from langchain_community.embeddings.fastembed import FastEmbedEmbeddings

from config import INPUT_FOLDER, STORAGE_FOLDER, COLLECTION_NAME, EMBEDDING_MODEL, OLLAMA_MODEL, OLLAMA_BASE_URL, QDRANT_MODE, QDRANT_URL, QDRANT_API_KEY
from ingestor import process_files

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_qdrant_client():
    if QDRANT_MODE == "url":
        return QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
    return QdrantClient(path=STORAGE_FOLDER)

app = FastAPI(title="Dodawanie do bazy danych agenta")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the dashboard files
app.mount("/dashboard", StaticFiles(directory=".", html=True), name="static")


class ChunkUpdate(BaseModel):
    content: str
    metadata: dict

class ChatRequest(BaseModel):
    query: str

@app.get("/")
async def root():
    return {"message": "Voyager API is running"}

@app.post("/chat")
async def chat_with_agent(request: ChatRequest):
    try:
        embeddings = FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
        client = get_qdrant_client()
        
        vector_store = QdrantVectorStore(
            client=client,
            collection_name=COLLECTION_NAME,
            embedding=embeddings,
        )

        # 1. Search for context
        relevant_docs = vector_store.similarity_search(request.query, k=3)
        context = "\n\n".join([doc.page_content for doc in relevant_docs])
        
        # 2. Setup Ollama
        llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)
        
        prompt = f"""Odpowiadaj po polsku tylko na podstawie poniższego kontekstu. 
Jeżeli odpowiedzi nie ma w kontekście, powiedz grzecznie, że nie posiadasz takiej wiedzy w bazie danych.

KONTEKST:
{context}

PYTANIE:
{request.query}

ODPOWIEDŹ:"""

        # 3. Call LLM
        response = llm.invoke(prompt)
        
        return {
            "answer": response.content,
            "sources": [{"content": doc.page_content, "metadata": doc.metadata} for doc in relevant_docs]
        }
            
    except Exception as e:
        logger.error(f"Error in chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/files")
async def list_files():
    files = []
    for filename in os.listdir(INPUT_FOLDER):
        path = os.path.join(INPUT_FOLDER, filename)
        if os.path.isfile(path):
            stats = os.stat(path)
            files.append({
                "name": filename,
                "size": stats.st_size,
                "modified": stats.st_mtime
            })
    return files

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_path = os.path.join(INPUT_FOLDER, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename, "status": "uploaded"}

@app.post("/scan")
async def scan_files():
    try:
        process_files()
        return {"status": "success", "message": "Scan and ingestion complete"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/chunks")
async def get_chunks(limit: int = 50, offset: Optional[str] = None):
    client = get_qdrant_client()
    try:
        # We need to scroll through points to get content and metadata
        result, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=limit,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )
        
        chunks = []
        for point in result:
            chunks.append({
                "id": str(point.id),
                "content": point.payload.get("page_content", ""),
                "metadata": point.payload.get("metadata", {})
            })
            
        return {"chunks": chunks, "next_offset": next_offset}
    except Exception as e:
        logger.error(f"Error fetching chunks: {e}")
        return {"chunks": [], "next_offset": None}

@app.delete("/chunks/{chunk_id}")
async def delete_chunk(chunk_id: str):
    client = get_qdrant_client()
    try:
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=rest_models.PointIdsList(
                points=[chunk_id]
            )
        )
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/chunks/{chunk_id}")
async def update_chunk(chunk_id: str, update: ChunkUpdate):
    client = get_qdrant_client()
    try:
        # Update payload in Qdrant
        client.set_payload(
            collection_name=COLLECTION_NAME,
            payload={
                "page_content": update.content,
                "metadata": update.metadata
            },
            points=[chunk_id]
        )
        return {"status": "updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
