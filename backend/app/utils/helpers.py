"""
Utility helper functions
"""
from typing import Any, Dict, List
from datetime import datetime
from bson import ObjectId
import re


def serialize_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Serialize MongoDB document for JSON response"""
    if doc is None:
        return None

    result = {}
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        elif isinstance(value, list):
            result[key] = [serialize_doc(item) if isinstance(item, dict) else
                          str(item) if isinstance(item, ObjectId) else item
                          for item in value]
        elif isinstance(value, dict):
            result[key] = serialize_doc(value)
        else:
            result[key] = value

    return result


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_object_id(id_str: str) -> bool:
    """Validate MongoDB ObjectId string"""
    return ObjectId.is_valid(id_str)


def paginate_results(
    items: List[Any],
    skip: int = 0,
    limit: int = 20,
    total: int = None
) -> Dict[str, Any]:
    """Create paginated response"""
    return {
        "items": items,
        "pagination": {
            "skip": skip,
            "limit": limit,
            "total": total or len(items),
            "has_more": (skip + len(items)) < (total or len(items))
        }
    }


def calculate_mastery_level(correct: int, total: int) -> float:
    """Calculate mastery level from correct/total"""
    if total == 0:
        return 0.0
    return round(correct / total, 2)


def get_difficulty_weight(difficulty: str) -> float:
    """Get weight for difficulty level"""
    weights = {
        "easy": 1.0,
        "medium": 1.5,
        "hard": 2.0
    }
    return weights.get(difficulty, 1.0)


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal"""
    # Remove path separators
    filename = filename.replace('/', '_').replace('\\', '_')
    # Remove special characters
    filename = re.sub(r'[^\w\-_\.]', '_', filename)
    return filename


def truncate_text(text: str, max_length: int = 200) -> str:
    """Truncate text to max length with ellipsis"""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extract simple keywords from text (basic implementation)"""
    # Remove punctuation and split
    words = re.findall(r'\b[a-zA-Z\u4e00-\u9fff]{2,}\b', text)
    # Get unique words, prioritize longer ones
    unique_words = list(set(words))
    unique_words.sort(key=len, reverse=True)
    return unique_words[:max_keywords]
