"""
Question and Answer models
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum


class QuestionType(str, Enum):
    """Question type enumeration"""
    MULTIPLE_CHOICE = "multiple_choice"
    SINGLE_CHOICE = "single_choice"
    SHORT_ANSWER = "short_answer"
    CODE = "code"
    FILL_BLANK = "fill_blank"


class DifficultyLevel(str, Enum):
    """Difficulty level enumeration"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionOption(BaseModel):
    """Option for multiple choice questions"""
    key: str  # A, B, C, D
    content: str
    is_correct: bool = False


class QuestionCreate(BaseModel):
    """Question creation request"""
    knowledge_base_id: str
    count: int = Field(default=5, ge=1, le=50)
    question_types: List[QuestionType] = [QuestionType.SINGLE_CHOICE, QuestionType.SHORT_ANSWER]
    difficulty: DifficultyLevel = DifficultyLevel.MEDIUM
    focus_on_weak_points: bool = True
    specific_topics: Optional[List[str]] = None


class Question(BaseModel):
    """Question model"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    knowledge_base_id: str

    # Question content
    question_type: QuestionType
    difficulty: DifficultyLevel
    content: str  # The question text
    options: Optional[List[QuestionOption]] = None  # For choice questions
    correct_answer: str  # The correct answer
    explanation: str  # Detailed explanation

    # Metadata
    knowledge_points: List[str]  # Related knowledge points
    source_chunks: List[str]  # Source content from knowledge base

    # Code question specific
    code_template: Optional[str] = None
    test_cases: Optional[List[dict]] = None
    programming_language: Optional[str] = None

    # Statistics
    times_answered: int = 0
    times_correct: int = 0

    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class Answer(BaseModel):
    """User answer submission"""
    question_id: str
    user_answer: str
    time_spent: Optional[int] = None  # in seconds

    # For code questions
    code_output: Optional[str] = None


class GradingResult(BaseModel):
    """Grading result for a single question"""
    question_id: str
    is_correct: bool
    score: float = Field(ge=0, le=100)  # 0-100
    user_answer: str
    correct_answer: str

    # Detailed feedback
    feedback: str
    explanation: str
    improvement_suggestions: List[str]

    # Related knowledge points
    weak_points_identified: List[str]
    recommended_topics: List[str]

    # For code questions
    test_results: Optional[List[dict]] = None
    code_analysis: Optional[str] = None


class QuestionSet(BaseModel):
    """A set of questions for a quiz/exam"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    knowledge_base_id: str
    title: str
    description: Optional[str] = None

    questions: List[Question]
    total_questions: int
    difficulty_distribution: dict  # {"easy": 2, "medium": 5, "hard": 3}

    # Progress
    questions_answered: int = 0
    correct_answers: int = 0

    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    class Config:
        populate_by_name = True


class QuizSubmission(BaseModel):
    """Quiz submission with all answers"""
    question_set_id: str
    answers: List[Answer]
    total_time_spent: int  # in seconds


class QuizResult(BaseModel):
    """Complete quiz result"""
    question_set_id: str
    user_id: str

    total_questions: int
    correct_answers: int
    score: float

    grading_results: List[GradingResult]

    # Overall analysis
    overall_feedback: str
    weak_points_summary: List[str]
    improvement_plan: str

    completed_at: datetime = Field(default_factory=datetime.utcnow)
