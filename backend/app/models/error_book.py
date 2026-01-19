"""
Error Book and Weakness Analysis models
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ErrorRecord(BaseModel):
    """Single error record"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    knowledge_base_id: str
    question_id: str
    knowledge_point_id: str

    # Question info
    question_content: str
    question_type: str
    difficulty: str

    # Answer info
    user_answer: str
    correct_answer: str

    # Analysis
    explanation: str
    mistake_type: str  # "concept_error", "calculation_error", "careless", etc.
    improvement_suggestion: str

    # Review status
    reviewed: bool = False
    review_count: int = 0
    last_reviewed: Optional[datetime] = None
    mastered: bool = False

    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class ErrorBook(BaseModel):
    """User's error book"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    knowledge_base_id: str

    # Statistics
    total_errors: int = 0
    reviewed_errors: int = 0
    mastered_errors: int = 0

    # Error distribution
    errors_by_knowledge_point: Dict[str, int] = {}
    errors_by_question_type: Dict[str, int] = {}
    errors_by_difficulty: Dict[str, int] = {}

    # Recent errors
    recent_error_ids: List[str] = []

    # Analysis
    top_weak_points: List[str] = []
    improvement_trend: List[Dict[str, Any]] = []  # [{date, error_count, correct_count}]

    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class WeaknessAnalysis(BaseModel):
    """Comprehensive weakness analysis"""
    user_id: str
    knowledge_base_id: str

    # Weak points ranking
    weak_points: List[Dict[str, Any]]  # [{knowledge_point_id, name, error_count, error_rate}]

    # Pattern analysis
    common_mistake_patterns: List[str]

    # Time-based analysis
    error_trend: List[Dict[str, Any]]  # [{date, count}]
    peak_error_times: List[str]  # Times when user makes most errors

    # Recommendations
    priority_review_topics: List[str]
    recommended_practice_plan: Dict[str, Any]
    estimated_improvement_time: int  # in minutes

    # Comparison
    compared_to_average: float  # How user compares to average (1.0 = average)
    percentile: float  # User's percentile among all users

    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ReviewSession(BaseModel):
    """Review session for error book"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    knowledge_base_id: str

    # Session details
    error_ids: List[str]
    focus_knowledge_points: List[str]

    # Progress
    reviewed_count: int = 0
    mastered_count: int = 0
    still_weak_count: int = 0

    # Generated questions for review
    review_question_ids: List[str] = []

    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    class Config:
        populate_by_name = True


class PersonalizedPlan(BaseModel):
    """Personalized study plan based on weaknesses"""
    user_id: str
    knowledge_base_id: str

    # Plan details
    title: str
    description: str

    # Steps
    steps: List[Dict[str, Any]]  # [{step_number, topic, action, estimated_time}]

    # Topics to focus
    focus_topics: List[Dict[str, Any]]

    # Questions to practice
    question_count: int
    question_distribution: Dict[str, int]  # {difficulty: count}

    # Progress tracking
    current_step: int = 0
    completed_steps: int = 0

    created_at: datetime = Field(default_factory=datetime.utcnow)
    estimated_completion: Optional[datetime] = None
