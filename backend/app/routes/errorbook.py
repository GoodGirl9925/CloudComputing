"""
Error book routes
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from datetime import datetime
from bson import ObjectId

from ..services.question_generator import question_generator
from ..models.question import DifficultyLevel, QuestionType
from .auth import get_current_active_user

router = APIRouter(prefix="/errorbook", tags=["errorbook"])

# Database connection
db = None


def set_database(database):
    global db
    db = database


@router.get("/list/{kb_id}")
async def list_errors(
        kb_id: str,
        reviewed: Optional[bool] = None,
        mastered: Optional[bool] = None,
        skip: int = 0,
        limit: int = 20,
        current_user: dict = Depends(get_current_active_user)
):
    """List error records for a knowledge base"""
    user_id = str(current_user["_id"])

    query = {
        "user_id": user_id,
        "knowledge_base_id": kb_id
    }

    if reviewed is not None:
        query["reviewed"] = reviewed

    if mastered is not None:
        query["mastered"] = mastered

    cursor = db.error_records.find(query).skip(skip).limit(limit).sort("created_at", -1)

    errors = []
    async for error in cursor:
        errors.append({
            "id": str(error["_id"]),
            "question_content": error.get("question_content"),
            "question_type": error.get("question_type"),
            "difficulty": error.get("difficulty"),
            "user_answer": error.get("user_answer"),
            "correct_answer": error.get("correct_answer"),
            "explanation": error.get("explanation"),
            "reviewed": error.get("reviewed", False),
            "review_count": error.get("review_count", 0),
            "mastered": error.get("mastered", False),
            "created_at": error.get("created_at")
        })

    total = await db.error_records.count_documents(query)

    return {
        "errors": errors,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/summary/{kb_id}")
async def get_error_summary(
        kb_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get error book summary and statistics"""
    user_id = str(current_user["_id"])

    # Get error book
    error_book = await db.error_books.find_one({
        "user_id": user_id,
        "knowledge_base_id": kb_id
    })

    if not error_book:
        return {
            "total_errors": 0,
            "reviewed_errors": 0,
            "mastered_errors": 0,
            "errors_by_difficulty": {},
            "errors_by_type": {},
            "top_weak_points": []
        }

    # Get detailed stats
    pipeline = [
        {"$match": {"user_id": user_id, "knowledge_base_id": kb_id}},
        {"$group": {
            "_id": None,
            "total": {"$sum": 1},
            "reviewed": {"$sum": {"$cond": ["$reviewed", 1, 0]}},
            "mastered": {"$sum": {"$cond": ["$mastered", 1, 0]}}
        }}
    ]

    stats = await db.error_records.aggregate(pipeline).to_list(1)
    stats = stats[0] if stats else {"total": 0, "reviewed": 0, "mastered": 0}

    # Errors by difficulty
    diff_pipeline = [
        {"$match": {"user_id": user_id, "knowledge_base_id": kb_id}},
        {"$group": {"_id": "$difficulty", "count": {"$sum": 1}}}
    ]
    diff_stats = await db.error_records.aggregate(diff_pipeline).to_list(None)
    errors_by_difficulty = {d["_id"]: d["count"] for d in diff_stats if d["_id"]}

    # Errors by type
    type_pipeline = [
        {"$match": {"user_id": user_id, "knowledge_base_id": kb_id}},
        {"$group": {"_id": "$question_type", "count": {"$sum": 1}}}
    ]
    type_stats = await db.error_records.aggregate(type_pipeline).to_list(None)
    errors_by_type = {t["_id"]: t["count"] for t in type_stats if t["_id"]}

    # Top weak points from knowledge graph
    weak_points = await db.knowledge_points.find({
        "knowledge_base_id": kb_id,
        "error_count": {"$gt": 0}
    }).sort("error_count", -1).limit(10).to_list(10)

    return {
        "total_errors": stats.get("total", 0),
        "reviewed_errors": stats.get("reviewed", 0),
        "mastered_errors": stats.get("mastered", 0),
        "errors_by_difficulty": errors_by_difficulty,
        "errors_by_type": errors_by_type,
        "top_weak_points": [
            {
                "id": str(wp["_id"]),
                "name": wp.get("name"),
                "error_count": wp.get("error_count", 0)
            }
            for wp in weak_points
        ]
    }


@router.get("/error/{error_id}")
async def get_error_detail(
        error_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get detailed information about an error"""
    error = await db.error_records.find_one({
        "_id": ObjectId(error_id),
        "user_id": str(current_user["_id"])
    })

    if not error:
        raise HTTPException(status_code=404, detail="Error record not found")

    return {
        "id": str(error["_id"]),
        "question_id": error.get("question_id"),
        "question_content": error.get("question_content"),
        "question_type": error.get("question_type"),
        "difficulty": error.get("difficulty"),
        "user_answer": error.get("user_answer"),
        "correct_answer": error.get("correct_answer"),
        "explanation": error.get("explanation"),
        "improvement_suggestion": error.get("improvement_suggestion"),
        "reviewed": error.get("reviewed", False),
        "review_count": error.get("review_count", 0),
        "last_reviewed": error.get("last_reviewed"),
        "mastered": error.get("mastered", False),
        "created_at": error.get("created_at")
    }


@router.post("/error/{error_id}/review")
async def mark_error_reviewed(
        error_id: str,
        mastered: bool = False,
        current_user: dict = Depends(get_current_active_user)
):
    """Mark an error as reviewed"""
    user_id = str(current_user["_id"])

    result = await db.error_records.update_one(
        {"_id": ObjectId(error_id), "user_id": user_id},
        {
            "$set": {
                "reviewed": True,
                "mastered": mastered,
                "last_reviewed": datetime.utcnow()
            },
            "$inc": {"review_count": 1}
        }
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Error record not found")

    # Update error book stats
    if mastered:
        await db.error_books.update_one(
            {"user_id": user_id},
            {"$inc": {"reviewed_errors": 1, "mastered_errors": 1}}
        )
    else:
        await db.error_books.update_one(
            {"user_id": user_id},
            {"$inc": {"reviewed_errors": 1}}
        )

    return {"message": "Error marked as reviewed"}


@router.post("/generate-review/{kb_id}")
async def generate_review_questions(
        kb_id: str,
        count: int = 5,
        current_user: dict = Depends(get_current_active_user)
):
    """Generate review questions based on error book"""
    user_id = str(current_user["_id"])

    # Get weak points
    weak_points = await db.knowledge_points.find({
        "knowledge_base_id": kb_id,
        "error_count": {"$gt": 0}
    }).sort("error_count", -1).limit(5).to_list(5)

    if not weak_points:
        raise HTTPException(status_code=400, detail="No weak points found")

    weak_point_data = [
        {"name": wp.get("name"), "error_count": wp.get("error_count", 0)}
        for wp in weak_points
    ]

    # Generate questions focusing on weak points
    try:
        questions = await question_generator.generate_questions(
            knowledge_base_id=kb_id,
            user_id=user_id,
            count=count,
            question_types=[QuestionType.SINGLE_CHOICE, QuestionType.SHORT_ANSWER],
            difficulty=DifficultyLevel.MEDIUM,
            focus_topics=[wp["name"] for wp in weak_point_data],
            weak_points=weak_point_data
        )

        # Store questions
        for q in questions:
            q["created_at"] = datetime.utcnow()
            q["is_review"] = True
            await db.questions.insert_one(q)

        return {
            "questions": questions,
            "focused_weak_points": [wp["name"] for wp in weak_point_data]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/weakness-analysis/{kb_id}")
async def get_weakness_analysis(
        kb_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get comprehensive weakness analysis"""
    user_id = str(current_user["_id"])

    # Get error statistics
    pipeline = [
        {"$match": {"user_id": user_id, "knowledge_base_id": kb_id}},
        {"$group": {
            "_id": "$knowledge_point_id",
            "error_count": {"$sum": 1},
            "last_error": {"$max": "$created_at"}
        }},
        {"$sort": {"error_count": -1}},
        {"$limit": 10}
    ]

    error_stats = await db.error_records.aggregate(pipeline).to_list(None)

    # Enrich with knowledge point names
    weak_points = []
    for stat in error_stats:
        if stat["_id"]:
            kp = await db.knowledge_points.find_one({"_id": ObjectId(stat["_id"])})
            if kp:
                weak_points.append({
                    "id": str(kp["_id"]),
                    "name": kp.get("name"),
                    "error_count": stat["error_count"],
                    "last_error": stat["last_error"]
                })

    # Get error trend (last 7 days)
    from datetime import timedelta
    week_ago = datetime.utcnow() - timedelta(days=7)

    trend_pipeline = [
        {"$match": {
            "user_id": user_id,
            "knowledge_base_id": kb_id,
            "created_at": {"$gte": week_ago}
        }},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
            "count": {"$sum": 1}
        }},
        {"$sort": {"_id": 1}}
    ]

    trend = await db.error_records.aggregate(trend_pipeline).to_list(None)
    error_trend = [{"date": t["_id"], "count": t["count"]} for t in trend]

    # Generate improvement plan
    improvement_plan = {
        "priority_topics": [wp["name"] for wp in weak_points[:3]],
        "recommended_questions": sum(wp["error_count"] for wp in weak_points[:3]) * 2,
        "estimated_time_minutes": sum(wp["error_count"] for wp in weak_points) * 5
    }

    return {
        "weak_points": weak_points,
        "error_trend": error_trend,
        "improvement_plan": improvement_plan,
        "total_errors_this_week": sum(t["count"] for t in trend)
    }


@router.delete("/error/{error_id}")
async def delete_error(
        error_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Delete an error record"""
    result = await db.error_records.delete_one({
        "_id": ObjectId(error_id),
        "user_id": str(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Error record not found")

    return {"message": "Error record deleted"}
