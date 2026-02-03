from docx import Document
import fitz

# def extract_docx_text(file):
#     doc = Document(file)
#     content = ''

#     for page in doc.paragraphs:
#         content += page.text
#     return content

# def extract_pdf_text(file):
#     try:
#         file.seek(0) 
#         pdf_bytes = file.read()

#         doc = fitz.open(stream=pdf_bytes, filetype="pdf")
#         content = chr(12).join([page.get_text() for page in doc])
        
#         return content
#     except Exception as e:
#         return False

# def extract_text(file):
#     if file.filename.endswith(".pdf"):
#         content = extract_pdf_text(file.file)
#         return content
#     elif file.filename.endswith(".docx"):
#         content = extract_docx_text(file.file)
#         return content
#     else:
#         raise ValueError("Unsupported file type")

import pdfplumber
from docx import Document
import os

def extract_from_pdf(file):
    """Extracts text by page and captures tables from PDF."""
    page_text = ''
    with pdfplumber.open(file.file) as pdf:
        for i, page in enumerate(pdf.pages):
            # 1. Extract the main text
            page_text += page.extract_text(layout=True, use_text_flow=True) or ""
            # 2. Extract tables and flatten them into a single string
            tables = page.extract_tables()
            table_strings = []
            
            for table in tables:
                for row in table:
                    # Clean None values, join cells with spaces, and join rows with newlines
                    clean_row = [str(cell) if cell is not None else "" for cell in row]
                    table_strings.append(" ".join(clean_row))
            
            # 3. Merge text and tables into one single paragraph
            merged_tables_text = " ".join(table_strings)
            single_paragraph = f"{page_text} {merged_tables_text}"
            
            # 4. Clean up extra whitespace/newlines to make it a true single paragraph
            # clean_paragraph = " ".join(single_paragraph.split())
            if(len(pdf.pages) == (i+1)):
                return single_paragraph

def extract_from_docx(file):
    """Extracts text by paragraph (sections) and tables from DOCX."""

    # If using FastAPI UploadFile, ensure we read from the beginning
    file.file.seek(0)
    doc = Document(file.file)
    
    para_strings = []
    # 1. Extract Paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            para_strings.append(para.text.strip())
            
    table_strings = []
    # 2. Extract Tables
    for table in doc.tables:
        for row in table.rows:
            # Extract text from each cell and join them
            clean_row = [cell.text.strip() for cell in row.cells if cell is not None]
            if any(clean_row): # Only add if row isn't empty
                table_strings.append(" ".join(clean_row))
    
    # 3. Combine Paragraphs and Tables
    # Join everything with a space
    combined_text = " ".join(para_strings) + " " + " ".join(table_strings)
    
    # 4. Final Clean: Remove all newlines, tabs, and extra spaces
    # This turns the entire document into one single continuous paragraph
    raw_text = " ".join(combined_text.split())
    
    print('Final Merged Text Length:', len(raw_text))
    return raw_text

def extract_from_text(file):
    '''Extracts content from "TEXT" file'''
    # 1. Reset the pointer to the start (crucial if read previously)
    file.file.seek(0)

    # 2. Read the bytes and decode them into a string
    content = file.file.read()

    # If 'content' is bytes (common in FastAPI/UploadFile), decode it
    if isinstance(content, bytes):
        content = content.decode("utf-8")
        
    return content
    
def extract_text(file):
    """Router function to handle file format detection."""

    if file.filename.endswith(".pdf"):
        content = extract_from_pdf(file)
        return content
    elif file.filename.endswith(".docx") or file.filename.endswith(".docs"):
        return extract_from_docx(file)
    elif file.filename.endswith(".txt") :
        print('inside docs')
        return extract_from_text(file)
    else:
        return f"Unsupported format"
