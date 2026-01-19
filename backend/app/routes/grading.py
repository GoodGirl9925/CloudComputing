"""
Grading routes
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from datetime import datetime
from bson import ObjectId
from pydantic import BaseModel

from ..services.grading_service import grading_service
from ..services.knowledge_graph import knowledge_graph_service
from .auth import get_current_active_user

router = APIRouter(prefix="/grading", tags=["grading"])

# Database connection
db = None


def set_database(database):
    global db
    db = database


class AnswerSubmission(BaseModel):
    question_id: str
    user_answer: str
    time_spent: int = None  # seconds


class BatchSubmission(BaseModel):
    answers: List[AnswerSubmission]
    knowledge_base_id: str


@router.post("/submit")
async def submit_answer(
        submission: AnswerSubmission,
        current_user: dict = Depends(get_current_active_user)
):
    """Submit and grade a single answer"""
    user_id = str(current_user["_id"])

    # Get question
    question = await db.questions.find_one({
        "_id": ObjectId(submission.question_id)
    })

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Grade answer
    try:
        result = await grading_service.grade_answer(
            question=question,
            user_answer=submission.user_answer,
            knowledge_base_id=question.get("knowledge_base_id")
        )

        # Update question stats
        await db.questions.update_one(
            {"_id": ObjectId(submission.question_id)},
            {
                "$inc": {
                    "times_answered": 1,
                    "times_correct": 1 if result.is_correct else 0
                }
            }
        )

        # Update user stats
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$inc": {
                    "total_questions_answered": 1,
                    "correct_answers": 1 if result.is_correct else 0
                }
            }
        )

        # Handle incorrect answer - add to error book
        if not result.is_correct:
            await _record_error(
                user_id=user_id,
                question=question,
                result=result,
                submission=submission
            )

            # Update knowledge graph error counts
            for kp_name in result.weak_points_identified:
                # Find knowledge point by name
                kp = await db.knowledge_points.find_one({
                    "knowledge_base_id": question.get("knowledge_base_id"),
                    "name": kp_name
                })
                if kp:
                    await knowledge_graph_service.increment_error_count(str(kp["_id"]))
        else:
            # Update correct counts
            for kp_name in question.get("knowledge_points", []):
                kp = await db.knowledge_points.find_one({
                    "knowledge_base_id": question.get("knowledge_base_id"),
                    "name": kp_name
                })
                if kp:
                    await knowledge_graph_service.increment_correct_count(str(kp["_id"]))

        return {
            "question_id": submission.question_id,
            "is_correct": result.is_correct,
            "score": result.score,
            "user_answer": result.user_answer,
            "correct_answer": result.correct_answer,
            "feedback": result.feedback,
            "explanation": result.explanation,
            "improvement_suggestions": result.improvement_suggestions,
            "weak_points": result.weak_points_identified,
            "test_results": result.test_results,
            "code_analysis": result.code_analysis
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit-batch")
async def submit_batch(
        submission: BatchSubmission,
        current_user: dict = Depends(get_current_active_user)
):
    """Submit and grade multiple answers"""
    user_id = str(current_user["_id"])
    results = []
    total_score = 0
    correct_count = 0

    for answer in submission.answers:
        # Get question
        question = await db.questions.find_one({
            "_id": ObjectId(answer.question_id)
        })

        if not question:
            results.append({
                "question_id": answer.question_id,
                "error": "Question not found"
            })
            continue

        try:
            result = await grading_service.grade_answer(
                question=question,
                user_answer=answer.user_answer,
                knowledge_base_id=submission.knowledge_base_id
            )

            total_score += result.score
            if result.is_correct:
                correct_count += 1
            else:
                await _record_error(user_id, question, result, answer)

            results.append({
                "question_id": answer.question_id,
                "is_correct": result.is_correct,
                "score": result.score,
                "feedback": result.feedback,
                "explanation": result.explanation
            })

        except Exception as e:
            results.append({
                "question_id": answer.question_id,
                "error": str(e)
            })

    # Update user stats
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {
            "$inc": {
                "total_questions_answered": len(submission.answers),
                "correct_answers": correct_count
            }
        }
    )

    avg_score = total_score / len(submission.answers) if submission.answers else 0

    return {
        "results": results,
        "summary": {
            "total_questions": len(submission.answers),
            "correct_answers": correct_count,
            "average_score": avg_score,
            "accuracy_rate": correct_count / len(submission.answers) if submission.answers else 0
        }
    }


@router.post("/quiz/{quiz_id}/submit")
async def submit_quiz(
        quiz_id: str,
        answers: List[AnswerSubmission],
        current_user: dict = Depends(get_current_active_user)
):
    """Submit complete quiz for grading"""
    user_id = str(current_user["_id"])

    # Get quiz
    quiz = await db.quizzes.find_one({
        "_id": ObjectId(quiz_id),
        "user_id": user_id
    })

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    if quiz.get("completed_at"):
        raise HTTPException(status_code=400, detail="Quiz already completed")

    # Grade all answers
    results = []
    total_score = 0
    correct_count = 0
    weak_points_all = []

    for answer in answers:
        question = await db.questions.find_one({"_id": ObjectId(answer.question_id)})
        if not question:
            continue

        try:
            result = await grading_service.grade_answer(
                question=question,
                user_answer=answer.user_answer,
                knowledge_base_id=quiz.get("knowledge_base_id")
            )

            total_score += result.score
            if result.is_correct:
                correct_count += 1
            else:
                await _record_error(user_id, question, result, answer)
                weak_points_all.extend(result.weak_points_identified)

            results.append({
                "question_id": answer.question_id,
                "is_correct": result.is_correct,
                "score": result.score,
                "user_answer": result.user_answer,
                "correct_answer": result.correct_answer,
                "feedback": result.feedback,
                "explanation": result.explanation
            })

        except Exception as e:
            results.append({
                "question_id": answer.question_id,
                "error": str(e)
            })

    # Update quiz
    await db.quizzes.update_one(
        {"_id": ObjectId(quiz_id)},
        {
            "$set": {
                "questions_answered": len(answers),
                "correct_answers": correct_count,
                "completed_at": datetime.utcnow(),
                "results": results
            }
        }
    )

    # Update user stats
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {
            "$inc": {
                "total_questions_answered": len(answers),
                "correct_answers": correct_count
            }
        }
    )

    # Generate overall feedback
    avg_score = total_score / len(answers) if answers else 0
    unique_weak_points = list(set(weak_points_all))

    return {
        "quiz_id": quiz_id,
        "results": results,
        "summary": {
            "total_questions": len(answers),
            "correct_answers": correct_count,
            "average_score": avg_score,
            "accuracy_rate": correct_count / len(answers) if answers else 0,
            "weak_points": unique_weak_points[:10],
            "passed": avg_score >= 60
        },
        "completed_at": datetime.utcnow().isoformat()
    }


@router.post("/code/run")
async def run_code(
        question_id: str,
        code: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Run code against test cases"""
    question = await db.questions.find_one({
        "_id": ObjectId(question_id)
    })

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    if question.get("question_type") != "code":
        raise HTTPException(status_code=400, detail="Not a code question")

    try:
        result = await grading_service.grade_answer(
            question=question,
            user_answer=code,
            knowledge_base_id=question.get("knowledge_base_id")
        )

        return {
            "passed": result.is_correct,
            "score": result.score,
            "test_results": result.test_results,
            "code_analysis": result.code_analysis,
            "feedback": result.feedback
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def _record_error(user_id: str, question: dict, result, submission):
    """Record error to error book"""
    error_record = {
        "user_id": user_id,
        "knowledge_base_id": question.get("knowledge_base_id"),
        "question_id": str(question["_id"]),
        "knowledge_point_id": None,  # Will be updated if we find matching KP
        "question_content": question.get("content"),
        "question_type": question.get("question_type"),
        "difficulty": question.get("difficulty"),
        "user_answer": submission.user_answer,
        "correct_answer": result.correct_answer,
        "explanation": result.explanation,
        "mistake_type": "concept_error",  # Could be enhanced with LLM analysis
        "improvement_suggestion": "\n".join(result.improvement_suggestions),
        "reviewed": False,
        "review_count": 0,
        "mastered": False,
        "created_at": datetime.utcnow()
    }

    await db.error_records.insert_one(error_record)

    # Update error book summary
    await db.error_books.update_one(
        {"user_id": user_id, "knowledge_base_id": question.get("knowledge_base_id")},
        {
            "$inc": {"total_errors": 1},
            "$push": {"recent_error_ids": {"$each": [str(error_record["_id"])], "$slice": -50}},
            "$set": {"updated_at": datetime.utcnow()}
        },
        upsert=True
    )
