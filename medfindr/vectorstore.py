"""
Vector store implementation using Qdrant for semantic search.
"""

import os
from typing import List, Optional
from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.http import models


class MedicalVectorStore:
    """Vector store for medical documents using Qdrant and medical embeddings."""
    
    def __init__(self, collection_name: str = "medical_knowledge_base"):
        self.collection_name = collection_name
        self.embedding_model_name = "vectorranger/embeddinggemma-300m-medical-300k"
        self.embeddings = HuggingFaceEmbeddings(model_name=self.embedding_model_name)
        
        # Initialize Qdrant client
        qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.client = QdrantClient(url=qdrant_url)
        
        # Initialize vector store
        self.vector_store = None
        self._initialize_collection()
    
    def _initialize_collection(self):
        """Create collection if it doesn't exist."""
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=768,  # Gemma-300m output dimension
                    distance=models.Distance.COSINE
                ),
            )
        
        # Connect LangChain to the collection
        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.collection_name,
            embedding=self.embeddings,
        )
    
    def add_documents(self, documents: List[Document]) -> List[str]:
        """Add documents to the vector store."""
        if not self.vector_store:
            self._initialize_collection()
        
        return self.vector_store.add_documents(documents)
    
    def similarity_search(self, query: str, k: int = 5, namespace: Optional[str] = None) -> List[Document]:
        """Search for similar documents, optionally filtered by namespace."""
        if not self.vector_store:
            self._initialize_collection()
        
        qdrant_filter = None
        if namespace:
            qdrant_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="namespace",
                        match=models.MatchValue(value=namespace)
                    )
                ]
            )
        
        return self.vector_store.similarity_search(query, k=k, filter=qdrant_filter)
    
    def similarity_search_with_score(self, query: str, k: int = 5) -> List[tuple]:
        """Search for similar documents with scores."""
        if not self.vector_store:
            self._initialize_collection()
        
        return self.vector_store.similarity_search_with_score(query, k=k)


# Global vector store instance
_vector_store = None

def get_vector_store() -> MedicalVectorStore:
    """Get or create the global vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = MedicalVectorStore()
    return _vector_store
