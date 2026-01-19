"""
Knowledge Base and Knowledge Graph models
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    """Document type enumeration"""
    PDF = "pdf"
    TEXT = "text"
    DOCX = "docx"
    IMAGE = "image"
    AUDIO_TRANSCRIPT = "audio_transcript"


class DocumentStatus(str, Enum):
    """Document processing status"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(BaseModel):
    """Uploaded document model"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    knowledge_base_id: str

    filename: str
    original_filename: str
    file_path: str
    file_size: int
    document_type: DocumentType

    status: DocumentStatus = DocumentStatus.UPLOADING
    error_message: Optional[str] = None

    # Extracted content
    content: Optional[str] = None
    page_count: Optional[int] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None

    class Config:
        populate_by_name = True


class KnowledgeChunk(BaseModel):
    """A chunk of knowledge extracted from documents"""
    id: Optional[str] = Field(default=None, alias="_id")
    knowledge_base_id: str
    document_id: str

    content: str
    chunk_index: int

    # Vector embedding info
    embedding_id: Optional[str] = None

    # Metadata
    source_page: Optional[int] = None
    source_section: Optional[str] = None

    class Config:
        populate_by_name = True


class KnowledgePoint(BaseModel):
    """A knowledge point in the knowledge graph"""
    id: Optional[str] = Field(default=None, alias="_id")
    knowledge_base_id: str
    user_id: str

    name: str
    description: str
    category: Optional[str] = None

    # Related content
    related_chunks: List[str] = []  # Chunk IDs
    keywords: List[str] = []

    # Learning statistics
    error_count: int = 0
    correct_count: int = 0
    last_practiced: Optional[datetime] = None
    mastery_level: float = 0.0  # 0.0 - 1.0

    # Graph relationships (stored in Neo4j, referenced here)
    parent_id: Optional[str] = None
    children_ids: List[str] = []
    related_ids: List[str] = []

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class KnowledgeBase(BaseModel):
    """Knowledge base model"""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str

    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    tags: List[str] = []

    # Documents
    document_ids: List[str] = []
    total_documents: int = 0
    total_chunks: int = 0

    # Knowledge points
    knowledge_point_ids: List[str] = []
    total_knowledge_points: int = 0

    # Statistics
    total_questions_generated: int = 0
    total_practice_sessions: int = 0

    # Status
    is_indexed: bool = False
    last_indexed_at: Optional[datetime] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class KnowledgeBaseCreate(BaseModel):
    """Knowledge base creation request"""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    category: Optional[str] = None
    tags: List[str] = []


class KnowledgeGraph(BaseModel):
    """Knowledge graph visualization data"""
    knowledge_base_id: str

    nodes: List[Dict[str, Any]]  # [{id, name, error_count, mastery_level, ...}]
    edges: List[Dict[str, Any]]  # [{source, target, relationship_type}]

    # Statistics
    total_nodes: int
    total_edges: int
    weak_points: List[str]  # Node IDs with high error counts


class KnowledgeGraphNode(BaseModel):
    """Node data for visualization"""
    id: str
    name: str
    description: str
    category: Optional[str] = None

    error_count: int = 0
    correct_count: int = 0
    mastery_level: float = 0.0

    # Visual properties
    size: int = 20  # Node size based on importance
    color: str = "#4CAF50"  # Color based on mastery/errors

    children: List["KnowledgeGraphNode"] = []


class KnowledgeGraphEdge(BaseModel):
    """Edge data for visualization"""
    source: str
    target: str
    relationship: str  # "depends_on", "related_to", "part_of"
    weight: float = 1.0


class KnowledgePointDetail(BaseModel):
    """Detailed view of a knowledge point"""
    knowledge_point: KnowledgePoint

    # Related content
    related_chunks: List[KnowledgeChunk]
    related_questions: List[Any]  # Question summaries

    # Error analysis
    common_mistakes: List[str]
    improvement_suggestions: List[str]

    # Practice recommendation
    recommended_questions: int
    recommended_difficulty: str
