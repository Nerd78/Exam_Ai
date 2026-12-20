from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
    UnstructuredFileLoader
)
from langchain_core.documents import Document

from typing import List
from backend.app.ingestion.base import BaseLoader


class PDFLoader(BaseLoader):
    def __init__(self, path: str):
        self.path = path

    def load(self) -> List[Document]:
        return PyPDFLoader(self.path).load()


class DocxLoader(BaseLoader):
    def __init__(self, path: str):
        self.path = path

    def load(self) -> List[Document]:
        return Docx2txtLoader(self.path).load()


class TxtLoader(BaseLoader):
    def __init__(self, path: str):
        self.path = path

    def load(self) -> List[Document]:
        return TextLoader(self.path).load()


class GenericLoader(BaseLoader):
    """
    Fallback loader for PPT, HTML, Markdown, etc.
    """
    def __init__(self, path: str):
        self.path = path

    def load(self) -> List[Document]:
        return UnstructuredFileLoader(self.path).load()
