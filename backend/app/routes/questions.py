"""
Question generation routes
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from datetime import datetime
from bson import ObjectId

from ..config import settings
from ..models.question import QuestionCreate, QuestionType, DifficultyLevel
from ..services.question_generator import question_generator
from ..services.knowledge_graph import knowledge_graph_service
from .auth import get_current_active_user

router = APIRouter(prefix="/questions", tags=["questions"])

# Database connection (will be set in main.py)
db = None


def set_database(database):
    """Set the database instance"""
    global db
    db = database


@router.post("/generate")
async def generate_questions(
        request: QuestionCreate,
        current_user: dict = Depends(get_current_active_user)
):
    """Generate questions based on knowledge base"""
    user_id = str(current_user["_id"])

    # Verify knowledge base exists
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(request.knowledge_base_id),
        "user_id": user_id
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    if not kb.get("is_indexed"):
        raise HTTPException(status_code=400, detail="Knowledge base not indexed yet")

    # Get user's weak points
    weak_points = []
    if request.focus_on_weak_points:
        weak_points = await knowledge_graph_service.get_weak_points(
            request.knowledge_base_id, user_id, limit=5
        )

    # Get compressed history if available
    compressed_history = None
    cursor = db.conversation_archives.find(
        {"user_id": user_id, "knowledge_base_id": request.knowledge_base_id}
    ).sort("archived_at", -1).limit(1)

    async for archive in cursor:
        compressed_history = archive.get("compressed_summary")

    # Generate questions
    try:
        questions = await question_generator.generate_questions(
            knowledge_base_id=request.knowledge_base_id,
            user_id=user_id,
            count=request.count,
            question_types=request.question_types,
            difficulty=request.difficulty,
            focus_topics=request.specific_topics,
            weak_points=weak_points,
            compressed_history=compressed_history
        )

        # Evaluate difficulty
        questions = await question_generator.evaluate_difficulty(questions)

        # Store questions
        question_ids = []
        for q in questions:
            q["created_at"] = datetime.utcnow()
            q["times_answered"] = 0
            q["times_correct"] = 0
            result = await db.questions.insert_one(q)
            q["id"] = str(result.inserted_id)
            question_ids.append(str(result.inserted_id))

        # Update knowledge base stats
        await db.knowledge_bases.update_one(
            {"_id": ObjectId(request.knowledge_base_id)},
            {"$inc": {"total_questions_generated": len(questions)}}
        )

        return {
            "questions": questions,
            "count": len(questions),
            "weak_points_focused": [wp["name"] for wp in weak_points] if weak_points else []
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-code")
async def generate_code_question(
        knowledge_base_id: str,
        topic: str,
        programming_language: str = "python",
        difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
        current_user: dict = Depends(get_current_active_user)
):
    """Generate a code question"""
    user_id = str(current_user["_id"])

    # Verify knowledge base
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(knowledge_base_id),
        "user_id": user_id
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    try:
        question = await question_generator.generate_code_question(
            knowledge_base_id=knowledge_base_id,
            user_id=user_id,
            topic=topic,
            programming_language=programming_language,
            difficulty=difficulty
        )

        question["created_at"] = datetime.utcnow()
        result = await db.questions.insert_one(question)
        question["id"] = str(result.inserted_id)

        return question

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list/{kb_id}")
async def list_questions(
        kb_id: str,
        question_type: Optional[str] = None,
        difficulty: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
        current_user: dict = Depends(get_current_active_user)
):
    """List questions for a knowledge base"""
    user_id = str(current_user["_id"])

    query = {
        "knowledge_base_id": kb_id,
        "user_id": user_id
    }

    if question_type:
        query["question_type"] = question_type

    if difficulty:
        query["difficulty"] = difficulty

    cursor = db.questions.find(query).skip(skip).limit(limit).sort("created_at", -1)

    questions = []
    async for q in cursor:
        questions.append({
            "id": str(q["_id"]),
            "question_type": q.get("question_type"),
            "difficulty": q.get("difficulty"),
            "content": q.get("content"),
            "knowledge_points": q.get("knowledge_points", []),
            "times_answered": q.get("times_answered", 0),
            "times_correct": q.get("times_correct", 0),
            "created_at": q.get("created_at")
        })

    total = await db.questions.count_documents(query)

    return {
        "questions": questions,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/{question_id}")
async def get_question(
        question_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get a specific question"""
    question = await db.questions.find_one({
        "_id": ObjectId(question_id),
        "user_id": str(current_user["_id"])
    })

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    return {
        "id": str(question["_id"]),
        "question_type": question.get("question_type"),
        "difficulty": question.get("difficulty"),
        "content": question.get("content"),
        "options": question.get("options"),
        "code_template": question.get("code_template"),
        "test_cases": question.get("test_cases"),
        "programming_language": question.get("programming_language"),
        "knowledge_points": question.get("knowledge_points", []),
        "created_at": question.get("created_at")
    }


@router.delete("/{question_id}")
async def delete_question(
        question_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Delete a question"""
    result = await db.questions.delete_one({
        "_id": ObjectId(question_id),
        "user_id": str(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Question not found")

    return {"message": "Question deleted successfully"}


@router.post("/quiz")
async def create_quiz(
        knowledge_base_id: str,
        title: str,
        count: int = 10,
        difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
        question_types: List[QuestionType] = None,
        current_user: dict = Depends(get_current_active_user)
):
    """Create a quiz (question set)"""
    user_id = str(current_user["_id"])

    if not question_types:
        question_types = [QuestionType.SINGLE_CHOICE, QuestionType.SHORT_ANSWER]

    # Generate questions
    request = QuestionCreate(
        knowledge_base_id=knowledge_base_id,
        count=count,
        question_types=question_types,
        difficulty=difficulty,
        focus_on_weak_points=True
    )

    result = await generate_questions(request, current_user)
    questions = result["questions"]

    # Calculate difficulty distribution
    difficulty_dist = {}
    for q in questions:
        d = q.get("difficulty", "medium")
        difficulty_dist[d] = difficulty_dist.get(d, 0) + 1

    # Create quiz
    quiz = {
        "user_id": user_id,
        "knowledge_base_id": knowledge_base_id,
        "title": title,
        "question_ids": [q["id"] for q in questions],
        "total_questions": len(questions),
        "difficulty_distribution": difficulty_dist,
        "questions_answered": 0,
        "correct_answers": 0,
        "created_at": datetime.utcnow()
    }

    quiz_result = await db.quizzes.insert_one(quiz)

    return {
        "quiz_id": str(quiz_result.inserted_id),
        "title": title,
        "questions": questions,
        "total_questions": len(questions),
        "difficulty_distribution": difficulty_dist
    }


@router.get("/quiz/{quiz_id}")
async def get_quiz(
        quiz_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get quiz details"""
    quiz = await db.quizzes.find_one({
        "_id": ObjectId(quiz_id),
        "user_id": str(current_user["_id"])
    })

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    # Get questions
    questions = []
    for qid in quiz.get("question_ids", []):
        q = await db.questions.find_one({"_id": ObjectId(qid)})
        if q:
            questions.append({
                "id": str(q["_id"]),
                "question_type": q.get("question_type"),
                "difficulty": q.get("difficulty"),
                "content": q.get("content"),
                "options": q.get("options"),
                "code_template": q.get("code_template"),
                "programming_language": q.get("programming_language")
            })

    return {
        "quiz_id": str(quiz["_id"]),
        "title": quiz.get("title"),
        "questions": questions,
        "total_questions": quiz.get("total_questions", 0),
        "questions_answered": quiz.get("questions_answered", 0),
        "correct_answers": quiz.get("correct_answers", 0),
        "completed_at": quiz.get("completed_at"),
        "created_at": quiz.get("created_at")
    }
