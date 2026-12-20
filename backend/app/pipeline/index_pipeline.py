"""
Complete pipeline for document ingestion, processing, and vector storage.

Process flow:
1. Load documents from file(s)
2. Split documents into chunks
3. Generate embeddings
4. Store in vector database (FAISS)
"""

import os
import logging
from typing import List, Optional
from pathlib import Path

from langchain_core.documents import Document

from backend.app.ingestion.dispatcher import load_document
from backend.app.processing.splitter import split_documents
from backend.app.processing.embedding import get_embeddings
from backend.app.storage.vector_store import create_vectorstore, load_vectorstore

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IndexPipeline:
    """
    Complete pipeline for processing documents and building a vector index.
    """

    def __init__(self, index_path: str = "faiss_index"):
        """
        Initialize the pipeline.
        
        Args:
            index_path: Path where the FAISS index will be stored
        """
        self.index_path = index_path
        self.vectorstore = None

    def run(self, file_paths: List[str]) -> object:
        """
        Execute the complete pipeline: load -> split -> embed -> store.
        
        Args:
            file_paths: List of file paths to process (PDF, DOCX, TXT, etc.)
            
        Returns:
            The FAISS vectorstore object
        """
        logger.info(f"Starting pipeline for {len(file_paths)} file(s)")

        # Step 1: Load documents
        logger.info("Step 1: Loading documents...")
        documents = self._load_documents(file_paths)
        logger.info(f"Loaded {len(documents)} documents")

        if not documents:
            logger.warning("No documents loaded. Pipeline aborted.")
            return None

        # Step 2: Split documents
        logger.info("Step 2: Splitting documents into chunks...")
        chunks = split_documents(documents)
        logger.info(f"Created {len(chunks)} chunks")

        # Step 3: Embed and store
        logger.info("Step 3: Creating vector store...")
        self.vectorstore = create_vectorstore(chunks)
        logger.info(f"Vector store created and saved to {self.index_path}")

        return self.vectorstore

    def load_index(self) -> object:
        """
        Load an existing vectorstore from disk.
        
        Returns:
            The FAISS vectorstore object
        """
        if not os.path.exists(self.index_path):
            raise FileNotFoundError(f"Vector store not found at {self.index_path}")
        
        logger.info(f"Loading vector store from {self.index_path}")
        self.vectorstore = load_vectorstore()
        return self.vectorstore

    def query(self, query: str, k: int = 5) -> List[Document]:
        """
        Search the vector store for similar documents.
        
        Args:
            query: The search query
            k: Number of results to return
            
        Returns:
            List of Document objects similar to the query
        """
        if self.vectorstore is None:
            raise RuntimeError("Vector store not loaded. Call run() or load_index() first.")
        
        logger.info(f"Querying for: {query}")
        results = self.vectorstore.similarity_search(query, k=k)
        logger.info(f"Found {len(results)} results")
        
        return results

    def add_documents(self, file_paths: List[str]) -> object:
        """
        Add new documents to an existing index without rebuilding.
        
        Args:
            file_paths: List of new file paths to process
            
        Returns:
            The updated vectorstore object
        """
        if self.vectorstore is None:
            raise RuntimeError("Vector store not loaded. Call run() or load_index() first.")
        
        logger.info(f"Adding {len(file_paths)} new file(s) to existing index")

        # Load and process new documents
        documents = self._load_documents(file_paths)
        chunks = split_documents(documents)
        
        # Add to existing vectorstore
        embeddings = get_embeddings()
        self.vectorstore.add_documents(chunks)
        
        # Save updated index
        self.vectorstore.save_local(self.index_path)
        logger.info(f"Added {len(chunks)} new chunks. Index updated.")
        
        return self.vectorstore

    @staticmethod
    def _load_documents(file_paths: List[str]) -> List[Document]:
        """
        Load documents from multiple files.
        
        Args:
            file_paths: List of file paths to load
            
        Returns:
            List of loaded Document objects
        """
        all_documents = []
        
        for file_path in file_paths:
            try:
                if not os.path.exists(file_path):
                    logger.warning(f"File not found: {file_path}")
                    continue
                
                logger.info(f"Loading: {file_path}")
                docs = load_document(file_path)
                all_documents.extend(docs)
                logger.info(f"  → Loaded {len(docs)} documents")
                
            except Exception as e:
                logger.error(f"Error loading {file_path}: {str(e)}")
                continue
        
        return all_documents


# Convenience functions for quick usage
def build_index_from_files(file_paths: List[str], index_path: str = "faiss_index") -> IndexPipeline:
    """
    Quick function to build a complete index from files.
    
    Args:
        file_paths: List of file paths to process
        index_path: Where to save the index
        
    Returns:
        Initialized IndexPipeline instance
    """
    pipeline = IndexPipeline(index_path=index_path)
    pipeline.run(file_paths)
    return pipeline


def search_index(query: str, index_path: str = "faiss_index", k: int = 5) -> List[Document]:
    """
    Quick function to search an existing index.
    
    Args:
        query: Search query
        index_path: Path to the saved index
        k: Number of results
        
    Returns:
        List of relevant documents
    """
    pipeline = IndexPipeline(index_path=index_path)
    pipeline.load_index()
    return pipeline.query(query, k=k)
