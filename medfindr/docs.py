from typing import List
import os

import fitz
from docx import Document
from langchain_core.documents import Document as LangChainDocument

from .llm import get_llm
from .unstructure import process_unstructured_document


def read_documents(documents: List) -> str:
    """Read Chainlit uploaded documents and return concatenated content with filenames.

    Supports PDF, DOCX, and TXT files based on file extension.
    For PDFs, uses advanced unstructured processing if available.
    """
    text = ''
    for document in documents:
        if document.path.endswith('pdf'):
            # Try advanced processing first, fallback to simple if fails
            try:
                llm = get_llm()
                docs = process_unstructured_document(document.path, llm)
                text += '\n\nFile: ' + document.name + '\n'
                for doc in docs:
                    text += doc.page_content + '\n\n'
            except Exception as e:
                # Fallback to simple PDF reading
                doc = fitz.open(document.path)
                text += '\n\nFile: ' + document.name + '\n'
                for page in doc:
                    text += page.get_text()
        elif document.path.endswith('docx'):
            doc = Document(document.path)
            text += '\n\nFile: ' + document.name + '\n' + '\n'.join([para.text for para in doc.paragraphs])
        elif document.path.endswith('txt'):
            with open(document.path, 'r') as f:
                text += '\n\nFile: ' + document.name + '\n' + f.read()
    return text


def read_documents_as_langchain_docs(documents: List) -> List[LangChainDocument]:
    """Read Chainlit uploaded documents and return LangChain documents.
    
    For PDFs, uses advanced unstructured processing with tables and images.
    For other files, creates simple LangChain documents.
    """
    all_docs = []
    
    for document in documents:
        if document.path.endswith('pdf'):
            try:
                # Use advanced processing for PDFs
                llm = get_llm()
                docs = process_unstructured_document(document.path, llm)
                all_docs.extend(docs)
            except Exception as e:
                # Fallback to simple processing
                doc = fitz.open(document.path)
                content = '\n'.join([page.get_text() for page in doc])
                lang_doc = LangChainDocument(
                    page_content=content,
                    metadata={"source": document.name}
                )
                all_docs.append(lang_doc)
        elif document.path.endswith('docx'):
            doc = Document(document.path)
            content = '\n'.join([para.text for para in doc.paragraphs])
            lang_doc = LangChainDocument(
                page_content=content,
                metadata={"source": document.name}
            )
            all_docs.append(lang_doc)
        elif document.path.endswith('txt'):
            with open(document.path, 'r') as f:
                content = f.read()
            lang_doc = LangChainDocument(
                page_content=content,
                metadata={"source": document.name}
            )
            all_docs.append(lang_doc)
    
    return all_docs
