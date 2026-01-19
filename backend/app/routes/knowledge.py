"""
Knowledge graph routes
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from bson import ObjectId

from ..services.knowledge_graph import knowledge_graph_service
from .auth import get_current_active_user

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

# Database connection
db = None


def set_database(database):
    global db
    db = database


@router.get("/graph/{kb_id}")
async def get_knowledge_graph(
        kb_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get knowledge graph visualization data"""
    user_id = str(current_user["_id"])

    # Verify knowledge base access
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(kb_id),
        "user_id": user_id
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    graph_data = await knowledge_graph_service.get_knowledge_graph(kb_id, user_id)

    # If Neo4j not available, build from MongoDB
    if not graph_data["nodes"]:
        graph_data = await _build_graph_from_mongodb(kb_id, user_id)

    return graph_data


@router.get("/weak-points/{kb_id}")
async def get_weak_points(
        kb_id: str,
        limit: int = 10,
        current_user: dict = Depends(get_current_active_user)
):
    """Get top weak points for a knowledge base"""
    user_id = str(current_user["_id"])

    weak_points = await knowledge_graph_service.get_weak_points(kb_id, user_id, limit)

    # If Neo4j not available, get from MongoDB
    if not weak_points:
        weak_points = await _get_weak_points_from_mongodb(kb_id, user_id, limit)

    return {"weak_points": weak_points}


@router.get("/point/{kp_id}")
async def get_knowledge_point_detail(
        kp_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get detailed information about a knowledge point"""
    detail = await knowledge_graph_service.get_knowledge_point_detail(kp_id)

    if not detail:
        # Try MongoDB
        kp = await db.knowledge_points.find_one({"_id": ObjectId(kp_id)})
        if not kp:
            raise HTTPException(status_code=404, detail="Knowledge point not found")

        detail = {
            "id": str(kp["_id"]),
            "name": kp.get("name"),
            "description": kp.get("description", ""),
            "category": kp.get("category"),
            "keywords": kp.get("keywords", []),
            "error_count": kp.get("error_count", 0),
            "correct_count": kp.get("correct_count", 0),
            "mastery_level": kp.get("mastery_level", 0.0)
        }

    # Get related error records
    error_cursor = db.error_records.find({
        "knowledge_point_id": kp_id
    }).limit(10).sort("created_at", -1)

    errors = []
    async for error in error_cursor:
        errors.append({
            "id": str(error["_id"]),
            "question_content": error.get("question_content"),
            "user_answer": error.get("user_answer"),
            "correct_answer": error.get("correct_answer"),
            "created_at": error.get("created_at")
        })

    detail["recent_errors"] = errors

    return detail


@router.post("/point/{kb_id}")
async def create_knowledge_point(
        kb_id: str,
        name: str,
        description: str,
        category: Optional[str] = None,
        keywords: Optional[list] = None,
        parent_id: Optional[str] = None,
        current_user: dict = Depends(get_current_active_user)
):
    """Manually create a knowledge point"""
    user_id = str(current_user["_id"])

    # Verify knowledge base
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(kb_id),
        "user_id": user_id
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    # Create in Neo4j
    kp_id = await knowledge_graph_service.create_knowledge_point(
        knowledge_base_id=kb_id,
        user_id=user_id,
        name=name,
        description=description,
        category=category,
        keywords=keywords or [],
        parent_id=parent_id
    )

    # Also store in MongoDB for backup
    kp_doc = {
        "knowledge_base_id": kb_id,
        "user_id": user_id,
        "name": name,
        "description": description,
        "category": category,
        "keywords": keywords or [],
        "error_count": 0,
        "correct_count": 0,
        "mastery_level": 0.0,
        "neo4j_id": kp_id
    }

    result = await db.knowledge_points.insert_one(kp_doc)

    return {
        "id": str(result.inserted_id),
        "neo4j_id": kp_id,
        "name": name,
        "message": "Knowledge point created successfully"
    }


@router.post("/relationship")
async def create_relationship(
        source_id: str,
        target_id: str,
        relationship_type: str = "RELATED_TO",
        current_user: dict = Depends(get_current_active_user)
):
    """Create relationship between knowledge points"""
    await knowledge_graph_service.create_relationship(
        source_id, target_id, relationship_type
    )

    return {"message": "Relationship created successfully"}


@router.delete("/point/{kp_id}")
async def delete_knowledge_point(
        kp_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Delete a knowledge point"""
    # Delete from MongoDB
    result = await db.knowledge_points.delete_one({"_id": ObjectId(kp_id)})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Knowledge point not found")

    return {"message": "Knowledge point deleted successfully"}


async def _build_graph_from_mongodb(kb_id: str, user_id: str) -> dict:
    """Build knowledge graph from MongoDB when Neo4j is unavailable"""
    nodes = []
    edges = []

    # Get knowledge points
    cursor = db.knowledge_points.find({"knowledge_base_id": kb_id})

    async for kp in cursor:
        error_count = kp.get("error_count", 0)
        mastery_level = kp.get("mastery_level", 0.0)

        node = {
            "id": str(kp["_id"]),
            "name": kp.get("name", ""),
            "description": kp.get("description", ""),
            "category": kp.get("category", ""),
            "error_count": error_count,
            "correct_count": kp.get("correct_count", 0),
            "mastery_level": mastery_level,
            "size": 20 + error_count * 2,
            "color": _get_color(mastery_level, error_count)
        }
        nodes.append(node)

    # Build edges based on categories or keywords
    for i, node1 in enumerate(nodes):
        for node2 in nodes[i + 1:]:
            # Connect nodes in same category
            if node1.get("category") and node1["category"] == node2.get("category"):
                edges.append({
                    "source": node1["id"],
                    "target": node2["id"],
                    "relationship": "SAME_CATEGORY"
                })

    weak_points = [n["id"] for n in nodes if n["error_count"] >= 3]

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "weak_points": weak_points
    }


async def _get_weak_points_from_mongodb(kb_id: str, user_id: str, limit: int) -> list:
    """Get weak points from MongoDB"""
    cursor = db.knowledge_points.find({
        "knowledge_base_id": kb_id,
        "error_count": {"$gt": 0}
    }).sort("error_count", -1).limit(limit)

    weak_points = []
    async for kp in cursor:
        total = kp.get("error_count", 0) + kp.get("correct_count", 0)
        weak_points.append({
            "id": str(kp["_id"]),
            "name": kp.get("name"),
            "description": kp.get("description", ""),
            "error_count": kp.get("error_count", 0),
            "correct_count": kp.get("correct_count", 0),
            "error_rate": kp.get("error_count", 0) / total if total > 0 else 0,
            "mastery_level": kp.get("mastery_level", 0.0)
        })

    return weak_points


def _get_color(mastery_level: float, error_count: int) -> str:
    """Get node color based on mastery and errors"""
    if error_count >= 5:
        return "#f44336"  # Red
    elif error_count >= 3:
        return "#ff9800"  # Orange
    elif mastery_level >= 0.8:
        return "#4caf50"  # Green
    elif mastery_level >= 0.5:
        return "#2196f3"  # Blue
    else:
        return "#9e9e9e"  # Grey
