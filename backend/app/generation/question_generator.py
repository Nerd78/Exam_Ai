"""Production-grade question generation using Ollama and document context."""

import logging
import uuid
import time
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from backend.app.llm.ollama_connector import OllamaConnector
from backend.app.models import (
    Question,
    QuestionType,
    DifficultyLevel,
    MCQOption
)
from backend.app.generation.config import get_config
from backend.app.generation.json_utils import JSONRepair
from backend.app.generation.prompts import PromptTemplate
from backend.app.generation.cache import QuestionCache
from backend.app.generation.exceptions import (
    QuestionGenerationError,
    LLMGenerationError,
    JSONInsertionError,
    ValidationError
)

logger = logging.getLogger(__name__)


class QuestionValidator:
    """Validates generated questions for quality and completeness."""
    
    @staticmethod
    def validate_long_answer(data: Dict[str, Any]) -> None:
        """Validate long-answer question structure."""
        if not data.get("question") or len(str(data.get("question")).strip()) < 15:
            raise ValidationError("Question text is too short or missing")
        
        answer = str(data.get("expected_answer", "")).strip()
        if not answer or len(answer) < 30:
            raise ValidationError("Expected answer is too short - must be detailed (min 30 chars)")
    
    @staticmethod
    def validate_short_answer(data: Dict[str, Any]) -> None:
        """Validate short-answer question structure."""
        if not data.get("question") or len(str(data.get("question")).strip()) < 10:
            raise ValidationError("Question text is too short or missing")
        
        answer = str(data.get("expected_answer", "")).strip()
        if not answer or len(answer) < 5:
            raise ValidationError("Expected answer is too short or missing")
    
    @staticmethod
    def validate_mcq(data: Dict[str, Any]) -> None:
        """Validate MCQ structure."""
        if not data.get("question") or len(str(data.get("question")).strip()) < 8:
            raise ValidationError("Question text is too short or missing")
        
        options = data.get("options", {})
        if not options or len(options) < 4:
            raise ValidationError("MCQ must have 4 options")
        
        correct_answer = data.get("correct_answer")
        if correct_answer not in options:
            raise ValidationError(f"Correct answer '{correct_answer}' not in options")
        
        # Check that at least some options are non-empty
        non_empty_options = [opt for opt in options.values() if opt and len(str(opt).strip()) > 1]
        if len(non_empty_options) < 3:
            raise ValidationError(f"Too many empty options: only {len(non_empty_options)}/4 valid")


class QuestionGenerator(ABC):
    """Base class for question generation with production-grade features."""

    def __init__(
        self,
        ollama: Optional[OllamaConnector] = None,
        enable_cache: bool = True,
        enable_validation: bool = True
    ):
        self.ollama = ollama or OllamaConnector()
        self.config = get_config()
        self.cache = QuestionCache() if enable_cache else None
        self.validation_enabled = enable_validation
        logger.info(f"Initialized {self.__class__.__name__}")
    
    def _retry_with_backoff(
        self,
        prompt: str,
        max_retries: int = None,
        temperature: float = None
    ) -> str:
        """Generate LLM response with exponential backoff retry logic."""
        max_retries = max_retries or self.config.max_retries
        temperature = temperature or self.config.temperature
        
        last_error = None
        for attempt in range(max_retries):
            try:
                logger.debug(f"LLM generation attempt {attempt + 1}/{max_retries}")
                response = self.ollama.generate(prompt, temperature=temperature)
                return response
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = self.config.retry_delay * (self.config.retry_backoff ** attempt)
                    logger.warning(f"LLM error on attempt {attempt + 1}, retrying in {wait_time}s: {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"LLM generation failed after {max_retries} attempts: {e}")
        
        raise LLMGenerationError(f"Failed to generate after {max_retries} attempts: {last_error}")
    
    def _generate_with_validation(
        self,
        prompt: str,
        validator: callable,
        max_retries: int = None,
        question_type_name: str = "question"
    ) -> Dict[str, Any]:
        """Generate and validate, retrying if validation fails."""
        max_retries = max_retries or self.config.max_retries
        
        for attempt in range(max_retries):
            try:
                logger.debug(f"Generation+validation attempt {attempt + 1}/{max_retries}")
                response = self._retry_with_backoff(prompt)
                data = JSONRepair.extract_json(response)
                
                if not data:
                    raise JSONInsertionError("No JSON extracted from response")
                
                if self.validation_enabled:
                    validator(data)
                
                logger.info(f"{question_type_name} generated successfully on attempt {attempt + 1}")
                return data
            
            except (JSONInsertionError, ValidationError) as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Validation failed on attempt {attempt + 1}: {e}. Retrying...")
                else:
                    logger.error(f"Failed to generate valid {question_type_name} after {max_retries} attempts: {e}")
                    raise QuestionGenerationError(f"{question_type_name} generation failed: {e}")
        
        raise QuestionGenerationError("Unexpected error in generation loop")
    
    def _create_question_object(
        self,
        question_text: str,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        marks: int,
        topic: str,
        expected_answer: str = "",
        options: Optional[List[MCQOption]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Question:
        """Factory method to create Question objects with standard defaults."""
        return Question(
            id=str(uuid.uuid4()),
            question_text=question_text,
            question_type=question_type,
            difficulty=difficulty,
            marks=marks,
            expected_answer=expected_answer,
            topic=topic,
            options=options,
            source_document=None,
            metadata=metadata or {}
        )
    
    @abstractmethod
    def generate(
        self,
        topic: str,
        context: str,
        difficulty: DifficultyLevel,
        marks: int = 5
    ) -> Question:
        """Generate a question. Implemented by subclasses."""
        pass


class LongAnswerGenerator(QuestionGenerator):
    """Generate long-form answer questions."""

    def generate(
        self,
        topic: str,
        context: str,
        difficulty: DifficultyLevel,
        marks: int = None
    ) -> Question:
        """Generate a long-answer question."""
        marks = marks or self.config.long_answer_marks
        
        # Check cache
        if self.cache:
            cached = self.cache.get(topic, context, difficulty.value, "long_answer")
            if cached:
                logger.info("Using cached long-answer question")
                return self._create_question_object(
                    question_text=cached["question"],
                    question_type=QuestionType.LONG_ANSWER,
                    difficulty=difficulty,
                    marks=marks,
                    topic=topic,
                    expected_answer=cached.get("expected_answer", "")
                )
        
        # Generate prompt and response
        prompt = PromptTemplate.long_answer(topic, context, difficulty, marks)
        data = self._generate_with_validation(
            prompt, 
            QuestionValidator.validate_long_answer,
            question_type_name="Long-answer"
        )
        
        # Cache result
        if self.cache:
            self.cache.set(topic, context, difficulty.value, "long_answer", data)
        
        return self._create_question_object(
            question_text=data.get("question", ""),
            question_type=QuestionType.LONG_ANSWER,
            difficulty=difficulty,
            marks=marks,
            topic=topic,
            expected_answer=data.get("expected_answer", ""),
            metadata={"key_points": data.get("key_points", [])}
        )


class ShortAnswerGenerator(QuestionGenerator):
    """Generate short-form answer questions."""

    def generate(
        self,
        topic: str,
        context: str,
        difficulty: DifficultyLevel,
        marks: int = None
    ) -> Question:
        """Generate a short-answer question."""
        marks = marks or self.config.short_answer_marks
        
        # Check cache
        if self.cache:
            cached = self.cache.get(topic, context, difficulty.value, "short_answer")
            if cached:
                logger.info("Using cached short-answer question")
                return self._create_question_object(
                    question_text=cached["question"],
                    question_type=QuestionType.SHORT_ANSWER,
                    difficulty=difficulty,
                    marks=marks,
                    topic=topic,
                    expected_answer=cached.get("expected_answer", "")
                )
        
        # Generate prompt and response
        prompt = PromptTemplate.short_answer(topic, context, difficulty, marks)
        data = self._generate_with_validation(
            prompt, 
            QuestionValidator.validate_short_answer,
            question_type_name="Short-answer"
        )
        
        # Cache result
        if self.cache:
            self.cache.set(topic, context, difficulty.value, "short_answer", data)
        
        return self._create_question_object(
            question_text=data.get("question", ""),
            question_type=QuestionType.SHORT_ANSWER,
            difficulty=difficulty,
            marks=marks,
            topic=topic,
            expected_answer=data.get("expected_answer", "")
        )


class MCQGenerator(QuestionGenerator):
    """Generate multiple choice questions."""

    def generate(
        self,
        topic: str,
        context: str,
        difficulty: DifficultyLevel,
        marks: int = None
    ) -> Question:
        """Generate a multiple choice question."""
        marks = marks or self.config.mcq_marks
        
        # Check cache
        if self.cache:
            cached = self.cache.get(topic, context, difficulty.value, "mcq")
            if cached:
                logger.info("Using cached MCQ question")
                options = [
                    MCQOption(
                        option_id=opt_id,
                        text=cached["options"].get(opt_id, ""),
                        is_correct=(opt_id == cached["correct_answer"]),
                        explanation=cached.get("explanation", "")
                    )
                    for opt_id in ["A", "B", "C", "D"]
                ]
                expected_answer = f"{cached['correct_answer']}: {cached['options'].get(cached['correct_answer'], '')}"
                return self._create_question_object(
                    question_text=cached["question"],
                    question_type=QuestionType.MCQ,
                    difficulty=difficulty,
                    marks=marks,
                    topic=topic,
                    expected_answer=expected_answer,
                    options=options,
                    metadata={"explanation": cached.get("explanation", "")}
                )
        
        # Generate prompt and response
        prompt = PromptTemplate.mcq(topic, context, difficulty, marks)
        data = self._generate_with_validation(
            prompt, 
            QuestionValidator.validate_mcq,
            question_type_name="MCQ"
        )
        
        # Cache result
        if self.cache:
            self.cache.set(topic, context, difficulty.value, "mcq", data)
        
        # Build option objects
        options_data = data.get("options", {})
        correct_answer = data.get("correct_answer", "A")
        
        options = [
            MCQOption(
                option_id=opt_id,
                text=options_data.get(opt_id, ""),
                is_correct=(opt_id == correct_answer),
                explanation=data.get("explanation", "")
            )
            for opt_id in ["A", "B", "C", "D"]
        ]
        
        expected_answer = f"{correct_answer}: {options_data.get(correct_answer, '')}"
        
        return self._create_question_object(
            question_text=data.get("question", ""),
            question_type=QuestionType.MCQ,
            difficulty=difficulty,
            marks=marks,
            topic=topic,
            expected_answer=expected_answer,
            options=options,
            metadata={"explanation": data.get("explanation", "")}
        )