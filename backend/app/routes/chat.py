"""
Chat and Q&A routes
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional, Dict, Any
from datetime import datetime
from bson import ObjectId
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage,AIMessage
from ..services.rag_service import rag_service
from ..services.compression import compression_service
from ..config import settings
from .auth import get_current_active_user

router = APIRouter(prefix="/chat", tags=["chat"])

# Database connection
db = None


def set_database(database):
    global db
    db = database


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    knowledge_base_id: str
    message: str
    conversation_id: Optional[str] = None


class AnalyzeAnswerRequest(BaseModel):
    knowledge_base_id: str
    question_content: str
    user_answer: str
    correct_answer: str
    grading_result: dict


@router.post("/message")
async def send_message(
        request: ChatRequest,
        current_user: dict = Depends(get_current_active_user)
):
    """Send a message and get AI response"""
    user_id = str(current_user["_id"])
    print(f"DEBUG: Processing chat message: {request.message[:50]}...")

    # Verify knowledge base
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(request.knowledge_base_id),
        "user_id": user_id
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    # Get or create conversation
    if request.conversation_id:
        conversation = await db.conversations.find_one({
            "_id": ObjectId(request.conversation_id),
            "user_id": user_id
        })
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = {
            "user_id": user_id,
            "knowledge_base_id": request.knowledge_base_id,
            "messages": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        result = await db.conversations.insert_one(conversation)
        request.conversation_id = str(result.inserted_id)

    # 1. Search RAG context
    context_str_list = []
    sources = []
    
    try:
        # 搜索相关内容
        search_results = await rag_service.search(request.knowledge_base_id, request.message, top_k=4)
        print(f"DEBUG: RAG search found {len(search_results)} results")
        
        # 关键修复：从字典中提取 content
        for res in search_results:
            if isinstance(res, dict) and "content" in res:
                context_str_list.append(res["content"])
                sources.append(res)
            elif isinstance(res, str):
                context_str_list.append(res)
                
    except Exception as e:
        print(f"ERROR: RAG search failed: {e}")
        # 不中断对话，只是没有上下文

    # 2. Add message to history
    user_message = {
        "role": "user",
        "content": request.message,
        "timestamp": datetime.utcnow()
    }

    try:
        # 初始化 LLM (OpenRouter) - 修复参数名
        llm = ChatOpenAI(
            api_key=settings.OPENAI_API_KEY,  # 修改这里
            base_url=settings.OPENAI_BASE_URL,  # 修改这里
            model=settings.OPENAI_MODEL,  # 修改这里
            temperature=0.7,
            default_headers={
                "HTTP-Referer": "https://github.com/cutebabe",
                "X-Title": settings.APP_NAME
            }
        )


        # 构建 Prompt
        context_block = "\n\n".join(context_str_list)
        system_content = """你是一个专业的学习助手。
请主要基于提供的【上下文】来回答用户的问题。
如果上下文中包含答案，请详细解释。
如果上下文与问题无关，请利用你的通用知识回答，并告知用户知识库中未找到相关信息。"""
        
        # --- 新增：构建历史对话上下文 ---
        history_messages = []
        if conversation and "messages" in conversation:
            # 获取最近 10 条消息作为上下文 (避免超出 Token 限制)
            recent_msgs = conversation["messages"][-10:]
            for msg in recent_msgs:
                if msg["role"] == "user":
                    history_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    history_messages.append(AIMessage(content=msg["content"]))
        # -----------------------------

        user_content = f"基于以下上下文回答:\n{context_block}\n\n问题: {request.message}"
        
        # 调用 LLM：System -> History -> Current User Input
        messages = [SystemMessage(content=system_content)] + history_messages + [HumanMessage(content=user_content)]
        
        response = await llm.ainvoke(messages)
        response_text = response.content

    except Exception as e:
        print(f"ERROR: LLM generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")
    # (>>> 核心修改部分结束 <<<)

    assistant_message = {
        "role": "assistant",
        "content": response_text,
        "timestamp": datetime.utcnow(),
        "sources": [s.get("content", "")[:200] + "..." for s in sources[:2]]
    }

    # 4. Update conversation
    await db.conversations.update_one(
        {"_id": ObjectId(request.conversation_id)},
        {
            "$push": {"messages": {"$each": [user_message, assistant_message]}},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )

    # Compress if needed check
    # compression logic omitted for stability
    
    return {
        "conversation_id": request.conversation_id,
        "response": response_text,
        "sources": assistant_message["sources"]
    }


# @router.post("/analyze-answer")
# async def analyze_answer(
#         request: AnalyzeAnswerRequest,
#         current_user: dict = Depends(get_current_active_user)
# ):
#     """Analyze a graded answer and provide detailed explanation"""
#     user_id = str(current_user["_id"])

#     # Get context from knowledge base
#     context_str_list = []
#     try:
#         context_results = await rag_service.search(
#             request.knowledge_base_id,
#             request.question_content,
#             top_k=5
#         )
@router.post("/analyze-answer")
async def analyze_answer(
        request: AnalyzeAnswerRequest,
        current_user: dict = Depends(get_current_active_user)
):
    # ...existing code...

    try:
        # 初始化 LLM - 修复参数名
        llm = ChatOpenAI(
            api_key=settings.OPENAI_API_KEY,  # 修改这里
            base_url=settings.OPENAI_BASE_URL,  # 修改这里
            model=settings.OPENAI_MODEL,  # 修改这里
            temperature=0.7,
            default_headers={
                "HTTP-Referer": "https://github.com/cutebabe",
                "X-Title": settings.APP_NAME
            }
        )
        # 关键修复：从字典中提取 content
        context_str_list = [r["content"] for r in context_results if isinstance(r, dict)]
    except Exception as e:
        print(f"Error searching context for analysis: {e}")

    # Build analysis prompt
    analysis_query = f"""请详细分析以下答题情况：

题目：{request.question_content}
正确答案：{request.correct_answer}
用户答案：{request.user_answer}

评语：{request.grading_result.get('feedback', '')}

请分析：
1. 用户答案的问题所在
2. 正确答案的解释
3. 相关知识点的详细说明
4. 建议的复习内容"""

    try:
        # 初始化 LLM
        llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_BASE_URL,
            model_name=settings.OPENAI_MODEL,
            temperature=0.7
        )

        context_block = "\n\n".join(context_str_list)
        system_content = "你是一个专业的学习辅导老师。请详细分析学生的答题情况，帮助学生理解错误原因，并提供针对性的学习建议。"
        user_content = f"参考资料:\n{context_block}\n\n{analysis_query}"

        messages = [
            SystemMessage(content=system_content),
            HumanMessage(content=user_content)
        ]

        llm_response = await llm.ainvoke(messages)
        response = llm_response.content

        # Create conversation
        conversation = {
            "user_id": user_id,
            "knowledge_base_id": request.knowledge_base_id,
            "type": "answer_analysis",
            "messages": [
                {
                    "role": "user",
                    "content": analysis_query,
                    "timestamp": datetime.utcnow()
                },
                {
                    "role": "assistant",
                    "content": response,
                    "timestamp": datetime.utcnow()
                }
            ],
            "created_at": datetime.utcnow()
        }

        result = await db.conversations.insert_one(conversation)

        return {
            "conversation_id": str(result.inserted_id),
            "analysis": response,
            "sources": [c[:200] for c in context_str_list[:3]]
        }

    except Exception as e:
        print(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations")
async def list_conversations(
        request: Optional[str] = None, # dummy for query param if needed
        kb_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
        current_user: dict = Depends(get_current_active_user)
):
    """List conversations history"""
    user_id = str(current_user["_id"])
    query = {"user_id": user_id}
    if kb_id:
        query["knowledge_base_id"] = kb_id

    cursor = db.conversations.find(query).sort("updated_at", -1).skip(skip).limit(limit)
    
    conversations = []
    async for conv in cursor:
        snippets = conv.get("messages", [])
        last_message = snippets[-1]["content"][:50] + "..." if snippets else "Empty conversation"
        conversations.append({
            "id": str(conv["_id"]),
            "last_message": last_message,
            "updated_at": conv.get("updated_at"),
            "messages": conv.get("messages", [])
        })

    return conversations

@router.get("/conversation/{conversation_id}")
async def get_conversation(
        conversation_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get a single conversation"""
    conv = await db.conversations.find_one({
        "_id": ObjectId(conversation_id),
        "user_id": str(current_user["_id"])
    })
    
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    return {
        "id": str(conv["_id"]),
        "knowledge_base_id": conv.get("knowledge_base_id"),
        "messages": conv.get("messages", []),
        "updated_at": conv.get("updated_at")
    }