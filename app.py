"""
Chainlit + OpenRouter Chatbot Application (Python Script Version)
--------------------------------------------------------------
This script replicates the Chainlit + OpenRouter integration with clear structure, 
descriptions, and inline documentation.
"""

# 1️⃣ Importing Required Libraries
from operator import itemgetter
import os
import subprocess
import threading
import requests
import asyncio
import time
import sqlite3
import uuid
import datetime
import bcrypt

from dotenv import load_dotenv
from typing import Dict, Optional

import chainlit as cl
from chainlit.types import ThreadDict

# Internal modules
from medfindr.llm import get_llm
from medfindr import docs
from medfindr.vectorstore import get_vector_store

# 2️⃣ Load Environment Variables and Define Global Variables
load_dotenv()


# NOTE: These environment variables are hardcoded for demonstration.
# In production, keep them in your .env file for better security.
os.environ['CHAINLIT_AUTH_SECRET'] = os.getenv("CHAINLIT_AUTH_SECRET")
os.environ['DATABASE_URL'] = os.getenv("DATABASE_URL")
os.environ['OPENROUTER_API_KEY'] = os.getenv("OPENROUTER_API_KEY")

# Initialize OpenRouter LLM
llm = get_llm()


# 3️⃣ Document Reader Function
def read_documents_wrapper(documents):
    """
    Recieves a list of chainlit file type, filters and opens them based on their extension
    Returns a text body containing al the file names along with their contents
    """
    return docs.read_documents(documents)

# 4️⃣ Authentication Callback

@cl.password_auth_callback
def auth_callback(username: str, password: str):
    """
    Simple password authentication callback for Chainlit.
    You can customize this for your actual authentication needs.
    """
    print(f"Login attempt: {username}")
    
    # For testing, accept any non-empty username/password
    if username and password:
        print(f"Authentication successful for: {username}")
        return cl.User(identifier=username)
    
    print("Authentication failed: empty username or password")
    return None

# 5️⃣ Chat Session Initialization

@cl.on_chat_start
async def on_chat_start():
    """
    Called when a new chat session starts. Initializes chat history.
    """
    cl.user_session.set('chat_history', [])
    # Create a per-session namespace to isolate embeddings per chat thread
    session_ns = str(uuid.uuid4())
    cl.user_session.set('namespace', session_ns)
    # Track whether this session has uploaded/processed documents
    cl.user_session.set('has_documents', False)

# 6️⃣ Database Layer for Chat History Persistence

@cl.data_layer
def get_data_layer():
    """
    Establish SQLAlchemy-based data layer for persisting chat history into SQLite.
    """
    from chainlit.data.sql_alchemy import SQLAlchemyDataLayer
    db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///database/medfindr_chat.db")
    return SQLAlchemyDataLayer(conninfo=db_url)

# 7️⃣ Resume Chat Session

@cl.on_chat_resume
async def on_chat_resume(thread: ThreadDict):
    """
    Reload previous chat history when resuming a chat thread.
    """
    cl.user_session.set("chat_history", [])
    for message in thread['steps']:
        if message['type'] == 'user_message':
            cl.user_session.get("chat_history").append(
                {'role':'user', 'content': message['output']}
            )
        elif message['type'] == 'assistant_message':
            cl.user_session.get("chat_history").append(
                {'role':'assistant', 'content': message['output']}
            )

# 8️⃣ Chat Message Handling Logic

@cl.on_message
async def on_message(message: cl.message):
    """
    Main chat handler which takes incoming user message, forwards it to OpenRouter LLM, 
    streams back response, and updates chat history, 
    reads documents and processes them.
    """
    chat_history = cl.user_session.get("chat_history")
    
    # Reading Files
    files = [file for file in message.elements]
    print(f"DEBUG: Found {len(files)} files in message.elements")
    for i, file in enumerate(files):
        print(f"DEBUG: File {i}: name={file.name}, path={file.path}, type={type(file)}")
    
    # Handle case where user uploads files without text
    if files and not message.content.strip():
        message.content = "Please process the uploaded file(s)."
        print(f"DEBUG: Empty message content, setting to: {message.content}")
    
    print(f"DEBUG: About to check files condition. files count: {len(files)}")
    
    if files:
        print(f"DEBUG: Entering file processing block")
        async with cl.Step('Processing Documents') as processing_step:
            await processing_step.send()
            loop = asyncio.get_event_loop()
            
            try:
                print(f"DEBUG: Starting document processing")
                # Process documents with unstructured
                doc_chunks = await loop.run_in_executor(None, docs.read_documents_as_langchain_docs, files)
                print(f"DEBUG: Processed {len(doc_chunks)} documents")
                
                # Add to vector store for semantic search
                vector_store = get_vector_store()
                # Tag each chunk with the session namespace before adding
                session_ns = cl.user_session.get('namespace')
                for d in doc_chunks:
                    d.metadata = d.metadata or {}
                    d.metadata['namespace'] = session_ns
                await loop.run_in_executor(None, vector_store.add_documents, doc_chunks)
                print(f"DEBUG: Added documents to vector store")
                
                # Update step with processing info
                processing_step.name = f"Processed {len(doc_chunks)} chunks from {len(files)} files"
                await processing_step.update()
                
                # Store document info in session for later retrieval
                cl.user_session.set("has_documents", True)
                # Cache a small window of recent chunks as a fallback context
                cl.user_session.set("last_chunks", doc_chunks[:8])
                print(f"DEBUG: Set has_documents to True")
                
            except Exception as e:
                print(f"DEBUG: Error in document processing: {str(e)}")
                await cl.Message(content=f"Error processing documents: {str(e)}").send()
                cl.user_session.set("has_documents", False)
            
            await processing_step.remove()
    else:
        print(f"DEBUG: No files found to process")
            
    chat_history.append({'role':'user', 'content':message.content})
    
    # Semantic search only if this session has uploaded documents
    context_docs = []
    if cl.user_session.get('has_documents', False):
        async with cl.Step('Searching Documents') as search_step:
            await search_step.send()
            loop = asyncio.get_event_loop()
            
            try:
                vector_store = get_vector_store()
                # Retrieve top-k similar documents within this session namespace
                session_ns = cl.user_session.get('namespace')
                relevant_docs = await loop.run_in_executor(
                    None,
                    vector_store.similarity_search,
                    message.content,
                    5,
                    session_ns
                )
                
                if relevant_docs:
                    context_docs = relevant_docs
                    search_step.name = f"Found {len(relevant_docs)} relevant document chunks"
                    await search_step.update()
                else:
                    # Fallback: use the most recently processed chunks in this session
                    fallback_docs = cl.user_session.get('last_chunks') or []
                    if fallback_docs:
                        context_docs = fallback_docs
                        search_step.name = f"Using {len(fallback_docs)} recent document chunks"
                        await search_step.update()
                        print("DEBUG: Using fallback recent chunks for context")
                    else:
                        search_step.name = "No relevant documents found"
                        await search_step.update()
                
            except Exception as e:
                print(f"DEBUG: Error during semantic search: {str(e)}")
                await cl.Message(content=f"Error searching documents: {str(e)}").send()
            
            await search_step.remove()
    
    # Create messages for LangChain format
    from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
    messages = []
    # Base system guidance so the model doesn't claim it can't process files
    base_system_prompt = (
        "You are a helpful medical AI assistant inside a Chainlit app. "
        "Uploaded files are pre-processed and converted into text chunks which may be provided below as 'Relevant Documents'. "
        "When answering, use any provided document excerpts. If no excerpts are provided, respond based on the user's question, "
        "and say if the documents may not contain the answer or ask a clarifying question. Do not claim you cannot access files; "
        "you only see the text excerpts that are provided to you."
    )
    messages.append(SystemMessage(content=base_system_prompt))
    for msg in chat_history:
        role = 'human' if msg['role'] == 'user' else ('ai' if msg['role'] == 'assistant' else msg['role'])
        if role == 'human':
            messages.append(HumanMessage(content=msg['content']))
        elif role == 'ai':
            messages.append(AIMessage(content=msg['content']))
        else:
            messages.append(SystemMessage(content=msg['content']))
    
    # Add context from semantic search if available
    if context_docs:
        context_text = "\n\n".join([
            f"Document {i+1}:\n{doc.page_content}" 
            for i, doc in enumerate(context_docs)
        ])
        messages.append(HumanMessage(content=f"""Relevant Documents (excerpts):
{context_text}

Please use the above excerpts to answer the next user message as accurately as possible."""))
    
    # Stream response from OpenRouter
    assistant_response = ''
    final_answer = cl.Message(content='')
    
    async with cl.Step(name='Generating Response', type='llm') as response_step:
        await response_step.send()
        
        # Stream the response
        async for chunk in llm.astream(messages):
            if chunk.content:
                assistant_response += chunk.content
                await final_answer.stream_token(chunk.content)
        
        response_duration = round(time.time() - time.time())
        response_step.name = f"Response generated"
        await response_step.update()

    await final_answer.send()
    chat_history.append({'role':'assistant', 'content':assistant_response})

# ✅ Application Setup Completed