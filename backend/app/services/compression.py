"""
Conversation Compression Service
"""
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import asyncio
from ..config import settings


class ConversationCompressionService:
    """Service for compressing conversation history"""

    def __init__(self):
        self.llm = None
        self._initialized = False

    # async def initialize(self):
    #     """Initialize LLM"""
    #     if self._initialized:
    #         return

    #     if settings.OPENAI_API_KEY:
    #         self.llm = ChatOpenAI(
    #             openai_api_key=settings.OPENAI_API_KEY,
    #             model=settings.OPENAI_MODEL,
    #             temperature=0.3
    #         )
    #     self._initialized = True
    async def initialize(self):
        """Initialize LLM"""
        if self._initialized:
            return

        if settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_BASE_URL, # 关键：指定 OpenRouter 地址
                model=settings.OPENAI_MODEL,
                temperature=0.3
            )
        self._initialized = True

    async def compress_conversation(
            self,
            messages: List[Dict[str, str]],
            max_length: int = 500
    ) -> str:
        """
        Compress conversation history into a summary

        Args:
            messages: List of messages with 'role' and 'content'
            max_length: Maximum length of compressed summary

        Returns:
            Compressed summary
        """
        await self.initialize()

        if not self.llm:
            # Fallback: simple truncation
            return self._simple_compress(messages, max_length)

        # Format conversation
        conversation_text = "\n".join([
            f"{m['role']}: {m['content']}"
            for m in messages
        ])

        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个对话摘要专家。将对话压缩成关键信息摘要。

要求：
1. 保留关键学习内容和知识点
2. 保留用户的问题和困惑点
3. 保留重要的错误和纠正
4. 移除客套话和重复内容
5. 控制在{max_length}字以内"""),
            ("human", """请压缩以下对话：

{conversation}

返回简洁的摘要（{max_length}字以内）：""")
        ])

        chain = prompt | self.llm

        response = await asyncio.to_thread(
            chain.invoke,
            {
                "conversation": conversation_text,
                "max_length": max_length
            }
        )

        return response.content[:max_length]

    def _simple_compress(
            self,
            messages: List[Dict[str, str]],
            max_length: int
    ) -> str:
        """Simple compression without LLM"""
        # Keep only user messages and extract key content
        key_content = []
        for m in messages:
            if m['role'] == 'user':
                # Keep questions
                content = m['content']
                if '?' in content or '？' in content:
                    key_content.append(f"问题: {content[:100]}")
            elif m['role'] == 'assistant':
                # Extract key points from assistant responses
                content = m['content']
                if len(content) > 200:
                    content = content[:200] + "..."
                key_content.append(f"回答要点: {content}")

        summary = "\n".join(key_content)
        return summary[:max_length]

    async def should_compress(
            self,
            messages: List[Dict[str, str]],
            threshold: int = None
    ) -> bool:
        """
        Check if conversation should be compressed

        Args:
            messages: List of messages
            threshold: Number of messages threshold

        Returns:
            True if should compress
        """
        threshold = threshold or settings.COMPRESSION_THRESHOLD
        return len(messages) >= threshold

    async def compress_and_archive(
            self,
            user_id: str,
            knowledge_base_id: str,
            messages: List[Dict[str, str]],
            mongodb_collection
    ) -> str:
        """
        Compress conversation and archive to database

        Args:
            user_id: User ID
            knowledge_base_id: Knowledge base ID
            messages: Messages to compress
            mongodb_collection: MongoDB collection for storage

        Returns:
            Compressed summary
        """
        summary = await self.compress_conversation(messages)

        # Archive to MongoDB
        archive_doc = {
            "user_id": user_id,
            "knowledge_base_id": knowledge_base_id,
            "original_message_count": len(messages),
            "compressed_summary": summary,
            "archived_at": asyncio.get_event_loop().time()
        }

        await mongodb_collection.insert_one(archive_doc)

        return summary

    async def get_compressed_context(
            self,
            user_id: str,
            knowledge_base_id: str,
            mongodb_collection,
            limit: int = 3
    ) -> str:
        """
        Get compressed context from previous conversations

        Args:
            user_id: User ID
            knowledge_base_id: Knowledge base ID
            mongodb_collection: MongoDB collection
            limit: Number of recent archives to include

        Returns:
            Combined compressed context
        """
        cursor = mongodb_collection.find(
            {
                "user_id": user_id,
                "knowledge_base_id": knowledge_base_id
            }
        ).sort("archived_at", -1).limit(limit)

        summaries = []
        async for doc in cursor:
            summaries.append(doc["compressed_summary"])

        if summaries:
            return "\n---\n".join(reversed(summaries))
        return ""


# Global instance
compression_service = ConversationCompressionService()
