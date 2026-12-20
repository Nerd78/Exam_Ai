"""Paper builder - assembles questions into structured papers."""

import logging
from typing import List, Dict, Optional
import math
import random
import uuid
from datetime import datetime

from backend.app.models import (
    Paper,
    PaperConfig,
    Question,
    QuestionType,
    DifficultyLevel
)
from backend.app.storage.vector_store import load_vectorstore
from backend.app.generation.question_generator import (
    LongAnswerGenerator,
    ShortAnswerGenerator,
    MCQGenerator
)
from backend.app.generation.paper_store import PaperStore
from backend.app.generation.context_retriever import ContextRetriever
from backend.app.llm.ollama_connector import OllamaConnector

logger = logging.getLogger(__name__)


class PaperBuilder:
    """Builds exam papers based on configuration and question pool."""
    
    def __init__(
        self,
        ollama: Optional[OllamaConnector] = None,
        vectorstore=None,
        storage_dir: str = "papers"
    ):
        """Initialize paper builder.
        
        Args:
            ollama: OllamaConnector for question generation
            vectorstore: FAISS vectorstore for document retrieval
            storage_dir: Directory to store generated papers
        """
        self.ollama = ollama or OllamaConnector()
        self.vectorstore = vectorstore or load_vectorstore()
        self.paper_store = PaperStore(storage_dir)
        self.context_retriever = ContextRetriever(self.vectorstore)
        
        self.long_answer_gen = LongAnswerGenerator(self.ollama)
        self.short_answer_gen = ShortAnswerGenerator(self.ollama)
        self.mcq_gen = MCQGenerator(self.ollama)
        
        logger.info("Initialized PaperBuilder")
    
    def _calculate_marks_per_question_type(
        self,
        config: PaperConfig,
        breakdown: Dict[QuestionType, Dict[DifficultyLevel, int]]
    ) -> Dict[QuestionType, int]:
        """Calculate marks per question for each type based on total_marks.
        
        Distribute total_marks across question types proportionally.
        
        Returns:
            {QuestionType.LONG_ANSWER: 5, QuestionType.SHORT_ANSWER: 3, QuestionType.MCQ: 1}
        """
        marks_per_type = {}
        total_q = config.total_questions
        
        for qtype, diff_counts in breakdown.items():
            # Count total questions of this type
            type_q_count = sum(diff_counts.values())
            
            if type_q_count == 0:
                continue
            
            # Percentage of total questions
            type_percentage = type_q_count / total_q
            
            # Allocated marks for this type
            type_marks_total = round(config.total_marks * type_percentage)
            
            # Marks per question of this type
            marks_per_q = max(1, round(type_marks_total / type_q_count))
            marks_per_type[qtype] = marks_per_q
            
            logger.debug(f"{qtype.value}: {type_q_count} questions × {marks_per_q} marks = {type_q_count * marks_per_q} total")
        
        return marks_per_type
    
    def generate_paper(
        self,
        config: PaperConfig,
        num_retrieval_results: int = 3
    ) -> Paper:
        """Generate a complete paper based on config.
        
        Args:
            config: PaperConfig with all constraints
            num_retrieval_results: How many doc chunks to retrieve per question
            
        Returns:
            Paper object with all questions (also saved to disk)
        """
        logger.info(f"Generating paper: {config.paper_name}")
        print(f"Generating paper: {config.paper_name}")
        
        # Calculate question breakdown
        breakdown = self._calculate_question_breakdown(config)
        
        # Calculate marks per question type
        marks_per_type = self._calculate_marks_per_question_type(config, breakdown)
        
        questions: List[Question] = []
        
        # Generate each type of question
        for qtype, count_per_difficulty in breakdown.items():
            marks = marks_per_type.get(qtype, 1)
            print(f"\nGenerating {qtype.value} questions ({marks} marks each)...")
            
            for difficulty, count in count_per_difficulty.items():
                for i in range(count):
                    try:
                        question = self._generate_single_question(
                            qtype,
                            difficulty,
                            config,
                            marks,
                            num_retrieval_results
                        )
                        questions.append(question)
                        print(f"  ✓ Generated {difficulty.value} {qtype.value} question {i+1}/{count}")
                    except Exception as e:
                        logger.error(f"Failed to generate question: {str(e)}")
                        print(f"  ✗ Failed to generate question: {str(e)}")
                        continue
        
        # Shuffle if configured
        if config.shuffle_questions:
            random.shuffle(questions)
        
        # Create paper object
        paper = Paper(
            id=str(uuid.uuid4()),
            config=config,
            questions=questions,
            created_at=datetime.now()
        )
        
        total_marks = sum(q.marks for q in paper.questions)
        print(f"\n✓ Paper generated: {len(questions)} questions, {total_marks} marks")
        
        # Save paper to disk
        paper_id = self.paper_store.save_paper(paper)
        logger.info(f"Paper saved with ID: {paper_id}")
        print(f"✓ Paper saved: {paper_id}")
        
        return paper
    
    def _calculate_question_breakdown(
        self,
        config: PaperConfig
    ) -> Dict[QuestionType, Dict[DifficultyLevel, int]]:
        """Calculate how many questions of each type and difficulty.
        
        Returns dict structure:
        {
            QuestionType.LONG_ANSWER: {
                DifficultyLevel.EASY: 2,
                DifficultyLevel.MEDIUM: 3,
                DifficultyLevel.HARD: 1
            },
            ...
        }
        """
        breakdown = {
            QuestionType.LONG_ANSWER: {},
            QuestionType.SHORT_ANSWER: {},
            QuestionType.MCQ: {}
        }
        
        # Calculate questions by type
        total_q = config.total_questions
        long_q = round(total_q * config.question_type_weightage.long_answer_percentage / 100)
        short_q = round(total_q * config.question_type_weightage.short_answer_percentage / 100)
        mcq_q = total_q - long_q - short_q  # Remainder goes to MCQ
        
        type_distribution = {
            QuestionType.LONG_ANSWER: long_q,
            QuestionType.SHORT_ANSWER: short_q,
            QuestionType.MCQ: mcq_q
        }
        
        # Distribute by difficulty
        easy_q = round(total_q * config.difficulty_weightage.easy_percentage / 100)
        medium_q = round(total_q * config.difficulty_weightage.medium_percentage / 100)
        hard_q = total_q - easy_q - medium_q
        
        difficulty_distribution = {
            DifficultyLevel.EASY: easy_q,
            DifficultyLevel.MEDIUM: medium_q,
            DifficultyLevel.HARD: hard_q
        }
        
        # Combine: distribute difficulty across types
        for qtype, type_count in type_distribution.items():
            if type_count == 0:
                continue
            
            # Proportion of total questions
            proportion = type_count / total_q
            
            for difficulty, diff_count in difficulty_distribution.items():
                # How many of this difficulty for this type
                count = round(diff_count * proportion)
                breakdown[qtype][difficulty] = count
        
        return breakdown
    
    def _generate_single_question(
        self,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        config: PaperConfig,
        marks: int,
        num_results: int
    ) -> Question:
        """Generate a single question.
        
        Args:
            question_type: Type of question to generate
            difficulty: Difficulty level
            config: Paper config (for marks, topics)
            marks: Marks allocated for this question
            num_results: Number of doc chunks to retrieve
            
        Returns:
            Generated Question object
        """
        # Get random topic if configured
        topic = random.choice(config.topics) if config.topics else "General"
        
        # Retrieve relevant document context using smart retrieval
        context, source_docs = self.context_retriever.retrieve_for_question_generation(
            topic,
            difficulty.value,
            num_chunks=num_results
        )
        
        if not context or len(context.strip()) < 50:
            logger.warning(f"Insufficient context for '{topic}'. Using fallback.")
            context = f"Based on study materials about: {topic}\nDifficulty level: {difficulty.value}"
        
        logger.debug(f"Generated question about '{topic}' from {len(source_docs)} document chunks (difficulty: {difficulty.value}, marks: {marks})")
        
        # Generate appropriate question type
        if question_type == QuestionType.LONG_ANSWER:
            return self.long_answer_gen.generate(topic, context, difficulty, marks)
        elif question_type == QuestionType.SHORT_ANSWER:
            return self.short_answer_gen.generate(topic, context, difficulty, marks)
        else:  # MCQ
            return self.mcq_gen.generate(topic, context, difficulty, marks)
    
    def regenerate_question(
        self,
        paper: Paper,
        question_index: int,
        num_retrieval_results: int = 3
    ) -> Paper:
        """Regenerate a specific question in a paper.
        
        Args:
            paper: Existing paper
            question_index: Index of question to regenerate
            num_retrieval_results: Doc chunks to retrieve
            
        Returns:
            Updated paper (also saved)
        """
        old_question = paper.questions[question_index]
        
        # Calculate marks for this question type
        breakdown = self._calculate_question_breakdown(paper.config)
        marks_per_type = self._calculate_marks_per_question_type(paper.config, breakdown)
        marks = marks_per_type.get(old_question.question_type, old_question.marks)
        
        logger.info(f"Regenerating question {question_index} in paper {paper.id}")
        
        new_question = self._generate_single_question(
            old_question.question_type,
            old_question.difficulty,
            paper.config,
            marks,
            num_retrieval_results
        )
        
        paper.questions[question_index] = new_question
        
        # Re-save the updated paper
        self.paper_store.save_paper(paper)
        logger.info(f"Saved regenerated question in paper {paper.id}")
        
        return paper
    
    def add_questions_to_paper(
        self,
        paper: Paper,
        additional_questions: int,
        num_retrieval_results: int = 3
    ) -> Paper:
        """Add more questions to an existing paper.
        
        Args:
            paper: Existing paper
            additional_questions: How many to add
            num_retrieval_results: Doc chunks to retrieve
            
        Returns:
            Updated paper with new questions (also saved)
        """
        logger.info(f"Adding {additional_questions} questions to paper {paper.id}")
        print(f"Adding {additional_questions} questions to paper...")
        
        # Calculate updated breakdown to find marks
        new_breakdown = self._calculate_question_breakdown(paper.config)
        marks_per_type = self._calculate_marks_per_question_type(paper.config, new_breakdown)
        
        for i in range(additional_questions):
            # Distribute new questions by current weightage
            rand = random.random() * 100
            long_pct = paper.config.question_type_weightage.long_answer_percentage
            short_pct = paper.config.question_type_weightage.short_answer_percentage
            
            if rand < long_pct:
                qtype = QuestionType.LONG_ANSWER
                marks = marks_per_type.get(QuestionType.LONG_ANSWER, 5)
            elif rand < long_pct + short_pct:
                qtype = QuestionType.SHORT_ANSWER
                marks = marks_per_type.get(QuestionType.SHORT_ANSWER, 3)
            else:
                qtype = QuestionType.MCQ
                marks = marks_per_type.get(QuestionType.MCQ, 1)
            
            # Random difficulty
            rand_diff = random.random() * 100
            if rand_diff < 30:
                difficulty = DifficultyLevel.EASY
            elif rand_diff < 80:
                difficulty = DifficultyLevel.MEDIUM
            else:
                difficulty = DifficultyLevel.HARD
            
            try:
                question = self._generate_single_question(
                    qtype, difficulty, paper.config, marks, num_retrieval_results
                )
                paper.questions.append(question)
                logger.info(f"Added question {i+1}/{additional_questions}")
                print(f"  ✓ Added question {i+1}")
            except Exception as e:
                logger.error(f"Failed to add question: {e}")
                print(f"  ✗ Failed to add question: {e}")
        
        # Re-save the updated paper
        self.paper_store.save_paper(paper)
        logger.info(f"Saved updated paper {paper.id}")
        
        return paper
