"""
Main FastAPI Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from motor.motor_asyncio import AsyncIOMotorClient
import redis.asyncio as redis
import os

from .config import settings
from .routes import (
    auth_router, upload_router, questions_router,
    grading_router, knowledge_router, chat_router, errorbook_router
)
from .routes import auth, upload, questions, grading, knowledge, chat, errorbook
from .services.rag_service import rag_service
from .services.knowledge_graph import knowledge_graph_service


# Database clients
mongodb_client = None
mongodb_db = None
redis_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    global mongodb_client, mongodb_db, redis_client

    # Initialize MongoDB
    try:
        mongodb_client = AsyncIOMotorClient(settings.MONGODB_URL, serverSelectionTimeoutMS=5000)
        mongodb_db = mongodb_client[settings.MONGODB_DB_NAME]
        
        # Test connection
        await mongodb_client.admin.command('ping')
        print("MongoDB connected successfully")

        # Create indexes
        await create_indexes(mongodb_db)
    except Exception as e:
        print(f"MongoDB connection failed: {e}")
        mongodb_db = None
        mongodb_client = None

    # Set database for routes (ensure db is set even if None to avoid NameError)
    # If connection failed, these routes will handle db=None gracefully or raise 503
    auth.set_database(mongodb_db)
    upload.set_database(mongodb_db)
    questions.set_database(mongodb_db)
    grading.set_database(mongodb_db)
    knowledge.set_database(mongodb_db)
    chat.set_database(mongodb_db)
    errorbook.set_database(mongodb_db)

    # Initialize Redis
    try:
        redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        await redis_client.ping()
        print("Redis connected successfully")
    except Exception as e:
        print(f"Redis connection failed: {e}")
        redis_client = None

    # Initialize RAG service
    try:
        await rag_service.initialize()
        print("RAG service initialized")
    except Exception as e:
        print(f"RAG service initialization failed: {e}")

    # Initialize Knowledge Graph service
    try:
        await knowledge_graph_service.initialize()
        print("Knowledge Graph service initialized")
    except Exception as e:
        print(f"Knowledge Graph service initialization failed: {e}")

    # Create upload directory
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.FAISS_INDEX_PATH, exist_ok=True)

    print(f"Application started - {settings.APP_NAME} v{settings.APP_VERSION}")

    yield

    # Cleanup
    if mongodb_client:
        mongodb_client.close()
    if redis_client:
        await redis_client.close()
    await knowledge_graph_service.close()

    print("Application shutdown complete")


async def create_indexes(db):
    """Create MongoDB indexes"""
    # Users
    await db.users.create_index("email", unique=True)
    await db.users.create_index("username", unique=True)

    # Knowledge bases
    await db.knowledge_bases.create_index("user_id")
    await db.knowledge_bases.create_index([("user_id", 1), ("name", 1)])

    # Documents
    await db.documents.create_index("knowledge_base_id")
    await db.documents.create_index("user_id")

    # Knowledge chunks
    await db.knowledge_chunks.create_index("knowledge_base_id")
    await db.knowledge_chunks.create_index("document_id")

    # Knowledge points
    await db.knowledge_points.create_index("knowledge_base_id")
    await db.knowledge_points.create_index([("knowledge_base_id", 1), ("name", 1)])

    # Questions
    await db.questions.create_index("user_id")
    await db.questions.create_index("knowledge_base_id")
    await db.questions.create_index([("knowledge_base_id", 1), ("question_type", 1)])

    # Error records
    await db.error_records.create_index("user_id")
    await db.error_records.create_index("knowledge_base_id")
    await db.error_records.create_index([("user_id", 1), ("knowledge_base_id", 1)])

    # Conversations
    await db.conversations.create_index("user_id")
    await db.conversations.create_index([("user_id", 1), ("knowledge_base_id", 1)])

    # Quizzes
    await db.quizzes.create_index("user_id")

    print("MongoDB indexes created")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered Learning Assessment System",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(upload_router, prefix=settings.API_V1_PREFIX)
app.include_router(questions_router, prefix=settings.API_V1_PREFIX)
app.include_router(grading_router, prefix=settings.API_V1_PREFIX)
app.include_router(knowledge_router, prefix=settings.API_V1_PREFIX)
app.include_router(chat_router, prefix=settings.API_V1_PREFIX)
app.include_router(errorbook_router, prefix=settings.API_V1_PREFIX)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    health = {
        "status": "healthy",
        "mongodb": "connected" if mongodb_db is not None else "disconnected",
        "redis": "connected" if redis_client is not None else "disconnected"
    }
    return health


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
