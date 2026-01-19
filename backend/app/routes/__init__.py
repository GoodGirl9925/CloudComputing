# Backend routes
from .auth import router as auth_router
from .upload import router as upload_router
from .questions import router as questions_router
from .grading import router as grading_router
from .knowledge import router as knowledge_router
from .chat import router as chat_router
from .errorbook import router as errorbook_router

__all__ = [
    "auth_router",
    "upload_router",
    "questions_router",
    "grading_router",
    "knowledge_router",
    "chat_router",
    "errorbook_router"
]
