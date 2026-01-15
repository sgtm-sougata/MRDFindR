# Semantic Search Setup with Qdrant

## Overview
The application now supports semantic search using Qdrant vector database and medical embeddings.

## Setup Instructions

### 1. Install Dependencies
```bash
pip install langchain-qdrant langchain-huggingface qdrant-client
```

### 2. Start Qdrant Server
```bash
# Using Docker (recommended)
docker run -p 6333:6333 qdrant/qdrant

# Or install locally
pip install qdrant-client
qdrant
```

### 3. Update Environment Variables
Add to your `.env` file:
```
QDRANT_URL=http://localhost:6333
```

## How It Works

### Document Upload Process
1. PDFs are processed using unstructured library
2. Documents are chunked intelligently by titles
3. Tables and images are extracted and summarized
4. Chunks are converted to embeddings using medical model
5. Embeddings are stored in Qdrant vector database

### Query Process
1. User query is converted to embedding
2. Vector similarity search finds top 5 relevant chunks
3. Retrieved chunks are added as context to LLM
4. LLM generates response based on retrieved context

## Features
- **Medical-specific embeddings**: Uses `vectorranger/embeddinggemma-300m-medical-300k`
- **Table and image processing**: Extracts and summarizes visual content
- **Intelligent chunking**: Title-based document partitioning
- **Semantic similarity**: Cosine similarity for document retrieval
- **Scalable storage**: Qdrant handles large document collections

## Usage
1. Upload PDF documents through the chat interface
2. Documents are automatically processed and stored
3. Ask questions about the uploaded documents
4. System retrieves relevant chunks and generates answers

## Troubleshooting
- Ensure Qdrant is running on localhost:6333
- Check if all dependencies are installed
- Verify QDRANT_URL in environment variables
