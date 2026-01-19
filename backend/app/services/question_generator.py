

"""
Question Generator Service
"""
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import json
import asyncio
import re
from ..config import settings
from ..models.question import QuestionType, DifficultyLevel
from .rag_service import rag_service


class QuestionGeneratorService:
    """Service for generating questions using LLM"""

    def __init__(self):
        self.llm = None
        self._initialized = False


    async def initialize(self):
        """Initialize LLM"""
        if self._initialized:
            return

        if settings.OPENAI_API_KEY:
            try:
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    api_key=settings.OPENAI_API_KEY,  # 修改这里
                    base_url=settings.OPENAI_BASE_URL,  # 修改这里
                    model=settings.OPENAI_MODEL,  # 修改这里
                    temperature=0.7,
                    default_headers={
                        "HTTP-Referer": "https://github.com/cutebabe",
                        "X-Title": settings.APP_NAME
                    }
                )
                self._initialized = True
                print("Question Generator initialized with OpenRouter")
            except Exception as e:
                print(f"Failed to initialize Question Generator LLM: {e}")

    def _get_type_instructions(self, question_types: List[QuestionType]) -> str:
        """Get instructions for question types"""
        instructions = []

        if QuestionType.SINGLE_CHOICE in question_types:
            instructions.append("""单选题(single_choice)：
- 必须包含 options 数组
- 4个选项(A/B/C/D)
- options格式: [{"key": "A", "content": "...", "is_correct": false}, ...]""")

        if QuestionType.MULTIPLE_CHOICE in question_types:
            instructions.append("""多选题(multiple_choice)：
- 必须包含 options 数组
- 4个选项
- 正确答案可能有多个，标记在 options 的 is_correct 中""")

        if QuestionType.SHORT_ANSWER in question_types:
            instructions.append("""简答题(short_answer)：
- 提供参考答案要点
- 无需 options 字段""")

        if QuestionType.CODE in question_types:
            instructions.append("""编程题(code)：
- 提供代码模板和测试用例""")

        return "\n".join(instructions)

    def _clean_json_string(self, json_str: str) -> str:
        """Clean potential markdown formatting from JSON string"""
        if "```json" in json_str:
            json_str = json_str.split("```json")[1]
        if "```" in json_str:
            json_str = json_str.split("```")[0]
        return json_str.strip()

    async def generate_questions(
            self,
            knowledge_base_id: str,
            user_id: str,
            count: int = 5,
            question_types: List[QuestionType] = None,
            difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
            focus_topics: List[str] = None,
            weak_points: List[Dict[str, Any]] = None,
            compressed_history: str = None
    ) -> List[Dict[str, Any]]:
        """Generate questions based on knowledge base"""
        await self.initialize()

        if not self.llm:
            raise ValueError("LLM not configured")

        question_types = question_types or [QuestionType.SINGLE_CHOICE, QuestionType.SHORT_ANSWER]

        # Get relevant content
        search_query = " ".join(focus_topics) if focus_topics else "核心概念 重要知识点"
        print(f"Searching RAG with query: {search_query}")
        
        try:
            # 尝试获取上下文
            context = await rag_service.search(knowledge_base_id, search_query, top_k=6)
        except Exception as e:
            print(f"RAG Search failed: {e}")
            context = []

        # 如果没有上下文，且不是强制要求代码题（代码题有时不需要上下文），则报错
        if not context and QuestionType.CODE not in question_types:
            # 尝试回退：如果知识库索引有问题，尝试不带上下文生成（基于主题），或者报错
            # 这里我们选择报错，提示用户重新上传，因为没有上下文的RAG没有意义
            raise ValueError("无法从知识库检索到内容。请尝试删除该知识库并重新上传文件，以确保索引格式正确。")

        context_text = "\n\n".join([c['content'] for c in context]) if context else "无特定上下文，请基于通用知识。"
        
        if len(context_text) > 12000:
            context_text = context_text[:12000]

        weak_points_text = ""
        if weak_points:
            weak_points_text = f"\n用户弱点(请重点覆盖): {', '.join([wp['name'] for wp in weak_points])}"

        history_text = ""
        if compressed_history:
            history_text = f"\n历史学习摘要: {compressed_history}"

        type_instructions = self._get_type_instructions(question_types)
        
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """你是一个教育专家。请根据提供的知识库内容生成测验题目。
必须且只能返回纯 JSON 数组格式。

输出 JSON 对象结构示例:
[
  {{
    "question_type": "single_choice",
    "content": "题干...",
    "difficulty": "medium",
    "options": [
      {{"key": "A", "content": "...", "is_correct": false}},
      {{"key": "B", "content": "...", "is_correct": true}}
    ],
    "correct_answer": "B",
    "explanation": "...",
    "knowledge_points": ["..."]
  }}
]

要求:
1. 生成 {count} 道题目
2. 难度: {difficulty}
3. 包含题型: {types}
"""),
            ("human", """上下文:
{context}
{weak_points}
{history}

请生成题目。""")
        ])

        chain = prompt_template | self.llm

        print("Invoking LLM for question generation...")
        try:
            response = await chain.ainvoke({
                "context": context_text,
                "weak_points": weak_points_text,
                "history": history_text,
                "count": count,
                "difficulty": difficulty.value,
                "types": ", ".join([t.value for t in question_types])
            })
            
            content = response.content
            cleaned_json = self._clean_json_string(content)
            
            # 解析 JSON
            try:
                questions = json.loads(cleaned_json)
            except json.JSONDecodeError:
                # 尝试用正则提取数组
                match = re.search(r'\[.*\]', cleaned_json, re.DOTALL)
                if match:
                    questions = json.loads(match.group(0))
                else:
                    # 尝试提取对象中的 questions 字段
                    match_obj = re.search(r'\{.*\}', cleaned_json, re.DOTALL)
                    if match_obj:
                        obj = json.loads(match_obj.group(0))
                        if "questions" in obj and isinstance(obj["questions"], list):
                            questions = obj["questions"]
                        else:
                            raise ValueError("无法解析返回数据结构")
                    else:
                        raise ValueError(f"无法解析 JSON: {content[:100]}...")

            # 数据清洗和补全
            final_questions = []
            if not isinstance(questions, list):
                 raise ValueError("LLM 返回的不是数组格式")

            for q in questions:
                # 检查必要字段
                if 'content' not in q: continue
                
                q.setdefault('question_type', 'short_answer')
                q['user_id'] = user_id
                q['knowledge_base_id'] = knowledge_base_id
                q['source_chunks'] = [c['content'][:100] for c in context[:2]] if context else []
                final_questions.append(q)

            if not final_questions:
                raise ValueError("没有有效的题目生成")

            return final_questions

        except Exception as e:
            print(f"Error in generation process: {e}")
            raise ValueError(f"生成题目失败: {str(e)}")

    async def evaluate_difficulty(self, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # 简化版，直接返回
        return questions


# Global instance
question_generator = QuestionGeneratorService()