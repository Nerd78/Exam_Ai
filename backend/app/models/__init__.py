"""Data models for paper generation, evaluation, and chat systems."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


class QuestionType(str, Enum):
    """Types of questions."""
    LONG_ANSWER = "long_answer"
    SHORT_ANSWER = "short_answer"
    MCQ = "mcq"


class DifficultyLevel(str, Enum):
    """Question difficulty levels."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass
class MCQOption:
    """Single MCQ option."""
    option_id: str  # A, B, C, D
    text: str
    is_correct: bool = False
    explanation: Optional[str] = None


@dataclass
class Question:
    """Represents a single question."""
    id: str
    question_text: str
    question_type: QuestionType
    difficulty: DifficultyLevel
    marks: int
    expected_answer: str
    topic: Optional[str] = None
    options: Optional[List[MCQOption]] = None  # For MCQ type
    source_document: Optional[str] = None  # Which doc this came from
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate question data."""
        if self.question_type == QuestionType.MCQ and not self.options:
            raise ValueError("MCQ questions must have options")
        if self.marks <= 0:
            raise ValueError("Marks must be positive")


@dataclass
class WeightageConfig:
    """Paper structure weightage."""
    long_answer_percentage: float = 50  # 0-100
    short_answer_percentage: float = 30
    mcq_percentage: float = 20
    
    def __post_init__(self):
        """Validate percentages sum to 100."""
        total = (
            self.long_answer_percentage +
            self.short_answer_percentage +
            self.mcq_percentage
        )
        if abs(total - 100) > 0.1:  # Allow small floating point errors
            raise ValueError(f"Weightages must sum to 100%, got {total}%")


@dataclass
class DifficultyWeightage:
    """Difficulty distribution in paper."""
    easy_percentage: float = 30
    medium_percentage: float = 50
    hard_percentage: float = 20
    
    def __post_init__(self):
        """Validate percentages sum to 100."""
        total = (
            self.easy_percentage +
            self.medium_percentage +
            self.hard_percentage
        )
        if abs(total - 100) > 0.1:
            raise ValueError(f"Difficulty percentages must sum to 100%, got {total}%")


@dataclass
class PaperConfig:
    """Configuration for paper generation."""
    paper_name: str
    total_questions: int
    total_marks: int
    duration_minutes: int
    passing_marks: int
    question_type_weightage: WeightageConfig = field(default_factory=WeightageConfig)
    difficulty_weightage: DifficultyWeightage = field(default_factory=DifficultyWeightage)
    topics: Optional[List[str]] = None  # Topics to include
    paper_style: str = "standard"  # "standard", "google_forms", "pdf"
    include_answers: bool = False  # Include answer key
    shuffle_questions: bool = True
    shuffle_options: bool = True  # For MCQs
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate config."""
        if self.total_questions <= 0:
            raise ValueError("Total questions must be positive")
        if self.total_marks <= 0:
            raise ValueError("Total marks must be positive")
        if self.passing_marks > self.total_marks:
            raise ValueError("Passing marks cannot exceed total marks")
        if self.duration_minutes <= 0:
            raise ValueError("Duration must be positive")


@dataclass
class Paper:
    """Complete exam paper."""
    id: str
    config: PaperConfig
    questions: List[Question]
    created_at: datetime = field(default_factory=datetime.now)
    created_by: Optional[str] = None
    export_status: Dict[str, Any] = field(default_factory=dict)  # Track exports
    
    def __post_init__(self):
        """Validate paper."""
        if len(self.questions) == 0:
            raise ValueError("Paper must have at least one question")
        if len(self.questions) != self.config.total_questions:
            print(
                f"  ⚠ Warning: Generated {len(self.questions)}/{self.config.total_questions} questions"
            )
        total_marks = sum(q.marks for q in self.questions)
        if total_marks != self.config.total_marks:
            print(
                f"  ⚠ Warning: Total marks {total_marks} vs config {self.config.total_marks}"
            )
    
    def get_questions_by_type(self, qtype: QuestionType) -> List[Question]:
        """Get all questions of a specific type."""
        return [q for q in self.questions if q.question_type == qtype]
    
    def get_questions_by_difficulty(self, level: DifficultyLevel) -> List[Question]:
        """Get all questions of a specific difficulty."""
        return [q for q in self.questions if q.difficulty == level]


@dataclass
class StudentAnswer:
    """Student's answer to a question."""
    question_id: str
    answer_text: str
    submitted_at: datetime = field(default_factory=datetime.now)
    time_taken_seconds: Optional[int] = None


@dataclass
class EvaluationResult:
    """Result of evaluating one answer."""
    question_id: str
    student_answer: str
    marks_obtained: float
    max_marks: int
    percentage: float
    feedback: str
    strengths: Optional[str] = None
    improvements: Optional[str] = None
    evaluated_at: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Recalculate percentage."""
        self.percentage = (self.marks_obtained / self.max_marks) * 100


@dataclass
class PaperSubmission:
    """Complete submission of a paper by student."""
    id: str
    paper_id: str
    student_name: str
    student_id: Optional[str] = None
    answers: List[StudentAnswer] = field(default_factory=list)
    evaluations: List[EvaluationResult] = field(default_factory=list)
    submitted_at: datetime = field(default_factory=datetime.now)
    
    @property
    def total_marks_obtained(self) -> float:
        """Calculate total marks obtained."""
        return sum(e.marks_obtained for e in self.evaluations)
    
    @property
    def total_marks(self) -> int:
        """Get total marks available."""
        return sum(e.max_marks for e in self.evaluations)
    
    @property
    def percentage(self) -> float:
        """Get percentage score."""
        if not self.evaluations:
            return 0
        return (self.total_marks_obtained / self.total_marks) * 100 if self.total_marks > 0 else 0


@dataclass
class ChatMessage:
    """Single message in chat history."""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    sources: Optional[List[str]] = None  # Document sources used


@dataclass
class ChatSession:
    """Chat session with document context."""
    id: str
    user_id: Optional[str] = None
    messages: List[ChatMessage] = field(default_factory=list)
    document_ids: List[str] = field(default_factory=list)  # Which docs are in context
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    def add_message(self, role: str, content: str, sources: Optional[List[str]] = None):
        """Add a message to chat history."""
        msg = ChatMessage(role=role, content=content, sources=sources)
        self.messages.append(msg)
        self.last_updated = datetime.now()
    
    def get_messages_for_ollama(self) -> List[dict]:
        """Convert to format Ollama expects."""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in self.messages
        ]