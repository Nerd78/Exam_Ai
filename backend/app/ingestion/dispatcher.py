from pathlib import Path
from typing import List
from langchain_core.documents import Document
        
from backend.app.ingestion.loaders import (
    PDFLoader,
    DocxLoader,
    TxtLoader,
    GenericLoader
)
from backend.app.ingestion.metadata import enrich_metadata



def load_document(path: str) -> List[Document]:
    ext = Path(path).suffix.lower()

    if ext == ".pdf":
        loader = PDFLoader(path)
    elif ext in [".docx", ".doc"]:
        loader = DocxLoader(path)
    elif ext == ".txt":
        loader = TxtLoader(path)
    else:
        loader = GenericLoader(path)

    docs = loader.load()
    return enrich_metadata(docs, path)
