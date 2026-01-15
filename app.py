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
from db import get_data_layer as make_data_layer
from medfindr.docs import read_documents as docs_read_documents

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
def read_documents(documents):
    """
    Recieves a list of chainlit file type, filters and opens them based on their extension
    Returns a text body containing al the file names along with their contents
    """
    return docs_read_documents(documents)

# 4️⃣ Authentication Callback

@cl.password_auth_callback
def auth_callback(username: str, password: str):
    """
    Simple password authentication callback for Chainlit.
    You can customize this for your actual authentication needs.
    """
    # Determine SQLite file path from DATABASE_URL (supports sqlite+aiosqlite and sqlite)
    db_url = os.getenv("DATABASE_URL") or "sqlite+aiosqlite:///database/medfindr_chat.db"
    if db_url.startswith("sqlite+aiosqlite:///"):
        db_path = db_url.replace("sqlite+aiosqlite:///", "", 1)
    elif db_url.startswith("sqlite:///"):
        db_path = db_url.replace("sqlite:///", "", 1)
    else:
        # Fallback to relative path
        db_path = "database/medfindr_chat.db"

    # Ensure directory exists
    db_dir = os.path.dirname(db_path) or "."
    os.makedirs(db_dir, exist_ok=True)

    # Signup on first login, else verify password
    try:
        con = sqlite3.connect(db_path)
        cur = con.cursor()
        cur.execute("SELECT password_hash FROM users WHERE identifier = ?", (username,))
        row = cur.fetchone()
        if row is None:
            # Create user (signup)
            pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            now = datetime.datetime.utcnow().isoformat()
            cur.execute(
                "INSERT INTO users (id, identifier, createdAt, metadata, password_hash) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), username, now, "{}", pw_hash),
            )
            con.commit()
            return cl.User(identifier=username)
        else:
            stored_hash = row[0]
            if stored_hash and bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8")):
                return cl.User(identifier=username)
            return None
    except Exception:
        # On any auth/storage failure, deny access
        return None
    finally:
        try:
            con.close()
        except Exception:
            pass

# 5️⃣ Chat Session Initialization

@cl.on_chat_start
async def on_chat_start():
    """
    Called when a new chat session starts. Initializes chat history.
    """
    cl.user_session.set('chat_history', [])

# 6️⃣ Database Layer for Chat History Persistence

@cl.data_layer
def get_data_layer():
    """
    Establish SQLAlchemy-based data layer for persisting chat history into SQLite.
    """
    return make_data_layer()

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
    if files:
        async with cl.Step('Reading Documents') as reading_documents:
            await reading_documents.send()
            loop = asyncio.get_event_loop()
            document_data = await loop.run_in_executor(None, read_documents, files)
            content = f'The user has uploaded the following files {document_data}, assist them in their queries if related to the uploaded files'
            print(content)
            chat_history.append({'role':'system', 'content':content})
            time.sleep(2) # Brief pause for document processing
            await reading_documents.remove()
            
    chat_history.append({'role':'user', 'content':message.content})
    
    # Create messages for LangChain format
    messages = []
    for msg in chat_history:
        messages.append((msg['role'], msg['content']))
    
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