"""Question bank management - store and organize generated questions."""

from typing import List, Optional, Dict
from dataclasses import dataclass, field
import json
import os
from datetime import datetime

from backend.app.models import (
    Question,
    QuestionType,
    DifficultyLevel
)


@dataclass
class QuestionBank:
    """Manages a bank of questions for reuse."""
    
    name: str
    questions: List[Question] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict = field(default_factory=dict)
    
    def add_question(self, question: Question):
        """Add a question to the bank."""
        if not any(q.id == question.id for q in self.questions):
            self.questions.append(question)
    
    def add_questions(self, questions: List[Question]):
        """Add multiple questions to the bank."""
        for question in questions:
            self.add_question(question)
    
    def get_question_by_id(self, question_id: str) -> Optional[Question]:
        """Retrieve a question by ID."""
        return next(
            (q for q in self.questions if q.id == question_id),
            None
        )
    
    def filter_by_type(self, qtype: QuestionType) -> List[Question]:
        """Get all questions of a specific type."""
        return [q for q in self.questions if q.question_type == qtype]
    
    def filter_by_difficulty(self, difficulty: DifficultyLevel) -> List[Question]:
        """Get all questions of a specific difficulty."""
        return [q for q in self.questions if q.difficulty == difficulty]
    
    def filter_by_topic(self, topic: str) -> List[Question]:
        """Get all questions on a specific topic."""
        return [q for q in self.questions if q.topic and topic.lower() in q.topic.lower()]
    
    def filter_by_marks(self, min_marks: int, max_marks: int) -> List[Question]:
        """Get questions within a marks range."""
        return [
            q for q in self.questions
            if min_marks <= q.marks <= max_marks
        ]
    
    def get_statistics(self) -> dict:
        """Get statistics about the question bank."""
        if not self.questions:
            return {
                "total_questions": 0,
                "by_type": {},
                "by_difficulty": {},
                "by_topic": {},
                "total_marks": 0
            }
        
        stats = {
            "total_questions": len(self.questions),
            "by_type": {},
            "by_difficulty": {},
            "by_topic": {},
            "total_marks": sum(q.marks for q in self.questions)
        }
        
        # Count by type
        for qtype in QuestionType:
            count = len(self.filter_by_type(qtype))
            if count > 0:
                stats["by_type"][qtype.value] = count
        
        # Count by difficulty
        for difficulty in DifficultyLevel:
            count = len(self.filter_by_difficulty(difficulty))
            if count > 0:
                stats["by_difficulty"][difficulty.value] = count
        
        # Count by topic
        topics = {}
        for question in self.questions:
            if question.topic:
                topics[question.topic] = topics.get(question.topic, 0) + 1
        stats["by_topic"] = topics
        
        return stats
    
    def save_to_file(self, filepath: str):
        """Save question bank to JSON file.
        
        Args:
            filepath: Path to save the JSON file
        """
        # Convert questions to JSON-serializable format
        questions_data = []
        for q in self.questions:
            q_dict = {
                "id": q.id,
                "question_text": q.question_text,
                "question_type": q.question_type.value,
                "difficulty": q.difficulty.value,
                "marks": q.marks,
                "expected_answer": q.expected_answer,
                "topic": q.topic,
                "source_document": q.source_document,
                "metadata": q.metadata
            }
            
            # Add MCQ options if present
            if q.options:
                q_dict["options"] = [
                    {
                        "option_id": opt.option_id,
                        "text": opt.text,
                        "is_correct": opt.is_correct,
                        "explanation": opt.explanation
                    }
                    for opt in q.options
                ]
            
            questions_data.append(q_dict)
        
        data = {
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
            "questions": questions_data
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
        
        print(f"Question bank saved to {filepath}")
    
    @classmethod
    def load_from_file(cls, filepath: str) -> "QuestionBank":
        """Load question bank from JSON file.
        
        Args:
            filepath: Path to load the JSON file from
            
        Returns:
            QuestionBank instance
        """
        with open(filepath, "r") as f:
            data = json.load(f)
        
        qb = cls(
            name=data.get("name", "Loaded Bank"),
            metadata=data.get("metadata", {})
        )
        
        # Reconstruct questions
        for q_data in data.get("questions", []):
            # Reconstruct options if present
            options = None
            if "options" in q_data:
                from backend.app.models import MCQOption
                options = [
                    MCQOption(
                        option_id=opt["option_id"],
                        text=opt["text"],
                        is_correct=opt.get("is_correct", False),
                        explanation=opt.get("explanation")
                    )
                    for opt in q_data["options"]
                ]
            
            question = Question(
                id=q_data["id"],
                question_text=q_data["question_text"],
                question_type=QuestionType(q_data["question_type"]),
                difficulty=DifficultyLevel(q_data["difficulty"]),
                marks=q_data["marks"],
                expected_answer=q_data["expected_answer"],
                topic=q_data.get("topic"),
                options=options,
                source_document=q_data.get("source_document"),
                metadata=q_data.get("metadata", {})
            )
            qb.add_question(question)
        
        print(f"Question bank loaded from {filepath}: {len(qb.questions)} questions")
        return qb
