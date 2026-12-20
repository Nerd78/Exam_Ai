"""Paper storage and persistence."""

import json
from pathlib import Path
from typing import Optional, List
import logging
from datetime import datetime

from backend.app.models import Paper

logger = logging.getLogger(__name__)


class PaperStore:
    """Handles paper storage and retrieval."""
    
    def __init__(self, storage_dir: str = "papers"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized PaperStore at {self.storage_dir}")
    
    def save_paper(self, paper: Paper) -> str:
        """Save a paper to disk. Returns paper ID."""
        paper_file = self.storage_dir / f"{paper.id}.json"
        
        try:
            # Convert paper to dict for serialization
            paper_data = {
                "id": paper.id,
                "config": {
                    "paper_name": paper.config.paper_name,
                    "total_questions": paper.config.total_questions,
                    "total_marks": paper.config.total_marks,
                    "duration_minutes": paper.config.duration_minutes,
                    "passing_marks": paper.config.passing_marks,
                },
                "questions": [
                    {
                        "id": q.id,
                        "question_text": q.question_text,
                        "question_type": q.question_type.value,
                        "difficulty": q.difficulty.value,
                        "marks": q.marks,
                        "expected_answer": q.expected_answer,
                        "topic": q.topic,
                        "options": [
                            {
                                "option_id": opt.option_id,
                                "text": opt.text,
                                "is_correct": opt.is_correct,
                                "explanation": opt.explanation
                            }
                            for opt in (q.options or [])
                        ] if q.options else [],
                        "metadata": q.metadata
                    }
                    for q in paper.questions
                ],
                "created_at": paper.created_at.isoformat() if paper.created_at else None,
                "total_marks": sum(q.marks for q in paper.questions)
            }
            
            with open(paper_file, 'w') as f:
                json.dump(paper_data, f, indent=2)
            
            logger.info(f"Saved paper {paper.id} to {paper_file}")
            return paper.id
        
        except Exception as e:
            logger.error(f"Failed to save paper: {e}")
            raise
    
    def get_paper(self, paper_id: str) -> Optional[dict]:
        """Retrieve a paper by ID. Returns dict (not Paper object)."""
        paper_file = self.storage_dir / f"{paper_id}.json"
        
        if not paper_file.exists():
            logger.warning(f"Paper {paper_id} not found")
            return None
        
        try:
            with open(paper_file, 'r') as f:
                data = json.load(f)
            logger.info(f"Loaded paper {paper_id}")
            return data
        except Exception as e:
            logger.error(f"Failed to load paper {paper_id}: {e}")
            return None
    
    def list_papers(self) -> List[str]:
        """List all saved paper IDs."""
        papers = [f.stem for f in self.storage_dir.glob("*.json")]
        return papers
    
    def delete_paper(self, paper_id: str) -> bool:
        """Delete a paper by ID."""
        paper_file = self.storage_dir / f"{paper_id}.json"
        
        if not paper_file.exists():
            logger.warning(f"Paper {paper_id} not found")
            return False
        
        try:
            paper_file.unlink()
            logger.info(f"Deleted paper {paper_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete paper {paper_id}: {e}")
            return False
