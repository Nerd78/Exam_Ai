"""Prompt templates for question generation."""

from enum import Enum
from backend.app.models import DifficultyLevel
from backend.app.generation.config import get_config


class PromptTemplate:
    """Base prompt templates for question generation."""
    
    @staticmethod
    def long_answer(topic: str, context: str, difficulty: DifficultyLevel, marks: int) -> str:
        """Generate prompt for long-answer questions."""
        config = get_config()
        context = context[:config.context_max_length]
        
        return f"""Based ONLY on the document provided, create a {difficulty.value} level long-answer question.

DOCUMENT CONTENT:
{context}

Create ONE comprehensive question that tests understanding of the above content. Include specific details from the document.

Reply ONLY with this JSON format on one line:
{{"question":"your question based on document","expected_answer":"detailed answer using document content","key_points":["specific point from doc","another specific point"]}}"""
    
    @staticmethod
    def short_answer(topic: str, context: str, difficulty: DifficultyLevel, marks: int) -> str:
        """Generate prompt for short-answer questions."""
        config = get_config()
        context = context[:config.context_max_length]
        
        return f"""Based ONLY on the document provided, create a {difficulty.value} level short-answer question.

DOCUMENT CONTENT:
{context}

Create ONE focused question that tests understanding of the document.

Reply ONLY with this JSON format on one line:
{{"question":"your focused question from document","expected_answer":"brief answer from document content"}}"""
    
    @staticmethod
    def mcq(topic: str, context: str, difficulty: DifficultyLevel, marks: int) -> str:
        """Generate prompt for multiple choice questions."""
        config = get_config()
        context = context[:config.context_max_length]
        
        return f"""Based ONLY on the document provided, create a {difficulty.value} level MCQ.

DOCUMENT CONTENT:
{context}

Create ONE MCQ where the correct answer is clearly stated in the document.

Reply with ONLY this JSON on one line:
{{"question":"MCQ based on document content","correct_answer":"A","options":{{"A":"correct answer from doc","B":"plausible wrong answer","C":"plausible wrong answer","D":"plausible wrong answer"}},"explanation":"why A is correct based on document"}}"""
