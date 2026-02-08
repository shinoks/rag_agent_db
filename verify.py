from qdrant_client import QdrantClient
from langchain_qdrant import QdrantVectorStore
from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
from config import STORAGE_FOLDER, COLLECTION_NAME, EMBEDDING_MODEL, QDRANT_MODE, QDRANT_URL, QDRANT_API_KEY

def verify_ingestion():
    embeddings = FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
    if QDRANT_MODE == "url":
        client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
    else:
        client = QdrantClient(path=STORAGE_FOLDER)
    
    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings
    )
    
    query = "What is Temporal Voyager?"
    results = vector_store.similarity_search(query, k=2)
    
    print(f"\nQuery: {query}")
    print("-" * 20)
    for i, res in enumerate(results):
        print(f"Result {i+1}:")
        print(f"Content: {res.page_content}")
        print(f"Metadata: {res.metadata}")
        print("-" * 10)

if __name__ == "__main__":
    verify_ingestion()
