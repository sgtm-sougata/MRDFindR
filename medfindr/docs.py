from typing import List

import fitz
from docx import Document


def read_documents(documents: List) -> str:
    """Read Chainlit uploaded documents and return concatenated content with filenames.

    Supports PDF, DOCX, and TXT files based on file extension.
    """
    text = ''
    for document in documents:
        if document.path.endswith('pdf'):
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
