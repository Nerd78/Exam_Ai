"""Caching layer for generated questions."""

import hashlib
import json
import logging
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class QuestionCache:
    """Simple file-based cache for generated questions."""
    
    def __init__(self, cache_dir: str = ".cache/questions"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def _generate_key(topic: str, context: str, difficulty: str, question_type: str) -> str:
        """Generate a cache key from generation parameters."""
        key_data = f"{topic}|{context}|{difficulty}|{question_type}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, topic: str, context: str, difficulty: str, question_type: str) -> Optional[Dict[str, Any]]:
        """Retrieve a cached question if it exists."""
        key = self._generate_key(topic, context, difficulty, question_type)
        cache_file = self.cache_dir / f"{key}.json"
        
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    logger.info(f"Cache hit for {question_type} question")
                    return data
            except Exception as e:
                logger.warning(f"Failed to read cache file {cache_file}: {e}")
        
        return None
    
    def set(self, topic: str, context: str, difficulty: str, question_type: str, data: Dict[str, Any]) -> None:
        """Cache a generated question."""
        key = self._generate_key(topic, context, difficulty, question_type)
        cache_file = self.cache_dir / f"{key}.json"
        
        try:
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
                logger.debug(f"Cached {question_type} question")
        except Exception as e:
            logger.warning(f"Failed to write cache file {cache_file}: {e}")
    
    def clear(self) -> None:
        """Clear all cached questions."""
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
            logger.info("Question cache cleared")
        except Exception as e:
            logger.warning(f"Failed to clear cache: {e}")
