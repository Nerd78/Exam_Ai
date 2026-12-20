"""Smart context retrieval from vector store."""

import logging
from typing import List, Optional
import random

logger = logging.getLogger(__name__)


class ContextRetriever:
    """Retrieves and processes context from vector store."""
    
    def __init__(self, vectorstore, min_context_length: int = 100):
        self.vectorstore = vectorstore
        self.min_context_length = min_context_length
    
    def retrieve_for_question_generation(
        self,
        topic: str,
        difficulty: str,
        num_chunks: int = 4,
        num_fallback: int = 2
    ) -> tuple[str, List[str]]:
        """Retrieve context specifically for question generation.
        
        Returns:
            (context_text, source_documents) - combined context and source chunks
        """
        queries = self._generate_retrieval_queries(topic, difficulty)
        
        all_docs = []
        seen_content = set()
        
        # Try multiple queries to get diverse context
        for query in queries:
            try:
                docs = self.vectorstore.similarity_search(query, k=num_chunks)
                
                for doc in docs:
                    content = doc.page_content.strip()
                    if content not in seen_content and len(content) > self.min_context_length:
                        all_docs.append(doc)
                        seen_content.add(content)
                
                if len(all_docs) >= num_chunks:
                    break
            except Exception as e:
                logger.warning(f"Query failed: {query} - {e}")
        
        # If we don't have enough docs, do a broader search
        if len(all_docs) < num_fallback:
            logger.debug(f"Fallback retrieval for '{topic}'")
            try:
                fallback_docs = self.vectorstore.similarity_search(topic, k=num_fallback)
                for doc in fallback_docs:
                    content = doc.page_content.strip()
                    if content not in seen_content:
                        all_docs.append(doc)
                        seen_content.add(content)
            except Exception as e:
                logger.warning(f"Fallback retrieval failed: {e}")
        
        # Combine context
        context_chunks = [doc.page_content for doc in all_docs[:num_chunks]]
        combined_context = "\n\n---\n\n".join(context_chunks)
        
        logger.debug(f"Retrieved {len(all_docs)} documents for '{topic}' ({len(combined_context)} chars)")
        
        return combined_context, context_chunks
    
    def _generate_retrieval_queries(self, topic: str, difficulty: str) -> List[str]:
        """Generate multiple diverse queries for better retrieval.
        
        Instead of just "Explain X", create queries that will find:
        - Definitions
        - Examples  
        - Explanations
        - Comparisons
        - Applications
        """
        queries = [
            f"{topic}",  # Direct topic
            f"What is {topic}",  # Definition
            f"{topic} definition",  # More specific definition
            f"{topic} examples",  # Real examples
            f"{topic} explained",  # Explanation
            f"{topic} {difficulty}",  # Difficulty-specific
        ]
        
        # Shuffle to get variety if multiple queries are used
        random.shuffle(queries)
        
        return queries
