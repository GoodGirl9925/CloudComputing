"""
Grading Service - AI-powered answer evaluation
"""
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import json
import asyncio
import subprocess
import tempfile
import os
from ..config import settings
from ..models.question import QuestionType, GradingResult
from .rag_service import rag_service


class GradingService:
    """Service for grading answers using LLM"""

    def __init__(self):
        self.llm = None
        self.llm_verifier = None  # Second LLM for verification
        self._initialized = False

    # async def initialize(self):
    #     """Initialize LLM instances"""
    #     if self._initialized:
    #         return

    #     if settings.OPENAI_API_KEY:
    #         self.llm = ChatOpenAI(
    #             openai_api_key=settings.OPENAI_API_KEY,
    #             model=settings.OPENAI_MODEL,
    #             temperature=0.3  # Lower temperature for more consistent grading
    #         )
    #         # Verifier LLM for multi-agent grading
    #         self.llm_verifier = ChatOpenAI(
    #             openai_api_key=settings.OPENAI_API_KEY,
    #             model=settings.OPENAI_MODEL,
    #             temperature=0.3
    #         )

    #     self._initialized = True
    async def initialize(self):
        """Initialize LLM instances"""
        if self._initialized:
            return

        if settings.OPENAI_API_KEY:
            # 主判卷模型
            self.llm = ChatOpenAI(
                # openai_api_key=settings.OPENAI_API_KEY,
                # openai_api_base=settings.OPENAI_BASE_URL, # 关键：指定 OpenRouter 地址
                # model=settings.OPENAI_MODEL,
                # temperature=0.3
                api_key=settings.OPENAI_API_KEY,  # 修改这里
                base_url=settings.OPENAI_BASE_URL,  # 修改这里
                model=settings.OPENAI_MODEL,  # 修改这里
                temperature=0.7,
                default_headers={
                    "HTTP-Referer": "https://github.com/cutebabe",
                    "X-Title": settings.APP_NAME
                }
            )
            # 校验模型
            self.llm_verifier = ChatOpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL, # 关键：指定 OpenRouter 地址
                model=settings.OPENAI_MODEL,
                temperature=0.3
            )

        self._initialized = True
    async def grade_answer(
            self,
            question: Dict[str, Any],
            user_answer: str,
            knowledge_base_id: str = None,
            use_multi_agent: bool = True
    ) -> GradingResult:
        """
        Grade a single answer

        Args:
            question: Question dict
            user_answer: User's answer
            knowledge_base_id: Knowledge base ID for context
            use_multi_agent: Use multiple LLM instances for fair grading

        Returns:
            GradingResult
        """
        await self.initialize()

        if not self.llm:
            raise ValueError("LLM not configured")

        question_type = question.get('question_type', 'short_answer')

        if question_type in ['single_choice', 'multiple_choice']:
            return await self._grade_choice_question(question, user_answer)
        elif question_type == 'code':
            return await self._grade_code_question(question, user_answer)
        else:
            return await self._grade_text_answer(
                question, user_answer, knowledge_base_id, use_multi_agent
            )

    async def _grade_choice_question(
            self,
            question: Dict[str, Any],
            user_answer: str
    ) -> GradingResult:
        """Grade multiple choice question"""
        correct_answer = question.get('correct_answer', '').upper().strip()
        user_answer = user_answer.upper().strip()

        # For multiple choice, compare sorted answers
        if question.get('question_type') == 'multiple_choice':
            correct_set = set(correct_answer.replace(',', '').replace(' ', ''))
            user_set = set(user_answer.replace(',', '').replace(' ', ''))
            is_correct = correct_set == user_set
            # Partial credit
            if not is_correct and user_set & correct_set:
                score = len(user_set & correct_set) / len(correct_set) * 100
            else:
                score = 100.0 if is_correct else 0.0
        else:
            is_correct = user_answer == correct_answer
            score = 100.0 if is_correct else 0.0

        # Get explanation
        explanation = question.get('explanation', '')

        feedback = "回答正确！" if is_correct else f"回答错误。正确答案是 {correct_answer}"

        suggestions = []
        if not is_correct:
            suggestions.append(f"复习相关知识点：{', '.join(question.get('knowledge_points', []))}")

        return GradingResult(
            question_id=question.get('id', question.get('_id', '')),
            is_correct=is_correct,
            score=score,
            user_answer=user_answer,
            correct_answer=correct_answer,
            feedback=feedback,
            explanation=explanation,
            improvement_suggestions=suggestions,
            weak_points_identified=question.get('knowledge_points', []) if not is_correct else [],
            recommended_topics=question.get('knowledge_points', []) if not is_correct else []
        )

    async def _grade_text_answer(
            self,
            question: Dict[str, Any],
            user_answer: str,
            knowledge_base_id: str = None,
            use_multi_agent: bool = True
    ) -> GradingResult:
        """Grade text/short answer question using LLM"""

        # Get additional context from knowledge base
        context = ""
        if knowledge_base_id:
            search_results = await rag_service.search(
                knowledge_base_id,
                question.get('content', ''),
                top_k=3
            )
            context = "\n".join([r['content'] for r in search_results])

        # Prometheus-style prompt for fair grading
        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个公正的评卷专家。使用以下评分标准评估答案：

评分标准(Prometheus评估法)：
1. 准确性(40%): 答案是否正确反映了核心概念
2. 完整性(30%): 答案是否覆盖了所有要点
3. 清晰度(20%): 表达是否清晰有逻辑
4. 深度(10%): 是否有深入理解的体现

评分规则：
- 90-100: 完全正确，表述清晰，有深度
- 70-89: 基本正确，有小错误或遗漏
- 50-69: 部分正确，有明显错误或遗漏
- 30-49: 大部分错误，但有部分正确内容
- 0-29: 完全错误或未作答

必须返回JSON格式"""),
            ("human", """题目: {question}

标准答案: {correct_answer}

参考资料: {context}

学生答案: {user_answer}

请评估学生答案，返回JSON格式：
{{
  "score": 分数(0-100),
  "is_correct": true/false (score>=60为true),
  "accuracy_score": 准确性得分,
  "completeness_score": 完整性得分,
  "clarity_score": 清晰度得分,
  "depth_score": 深度得分,
  "feedback": "总体反馈",
  "correct_parts": ["正确的部分"],
  "incorrect_parts": ["错误的部分"],
  "missing_parts": ["遗漏的部分"],
  "improvement_suggestions": ["改进建议"],
  "weak_points": ["薄弱知识点"]
}}""")
        ])

        chain = prompt | self.llm

        response = await asyncio.to_thread(
            chain.invoke,
            {
                "question": question.get('content', ''),
                "correct_answer": question.get('correct_answer', ''),
                "context": context,
                "user_answer": user_answer
            }
        )

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            result = json.loads(content)

            # Multi-agent verification
            if use_multi_agent and self.llm_verifier:
                verified_result = await self._verify_grading(question, user_answer, result)
                # Average the scores
                result['score'] = (result['score'] + verified_result.get('score', result['score'])) / 2
                result['is_correct'] = result['score'] >= 60

            return GradingResult(
                question_id=question.get('id', question.get('_id', '')),
                is_correct=result.get('is_correct', False),
                score=result.get('score', 0),
                user_answer=user_answer,
                correct_answer=question.get('correct_answer', ''),
                feedback=result.get('feedback', ''),
                explanation=question.get('explanation', ''),
                improvement_suggestions=result.get('improvement_suggestions', []),
                weak_points_identified=result.get('weak_points', []),
                recommended_topics=question.get('knowledge_points', [])
            )

        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse grading result: {str(e)}")

    async def _verify_grading(
            self,
            question: Dict[str, Any],
            user_answer: str,
            initial_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Verify grading with second LLM instance"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个评分审核专家。审核另一位评卷员的评分是否公正合理。

如果评分合理，保持原分数；如果有偏差，给出你认为合理的分数。

返回JSON格式"""),
            ("human", """题目: {question}
标准答案: {correct_answer}
学生答案: {user_answer}

初始评分: {initial_score}
初始反馈: {initial_feedback}

请审核评分，返回JSON：
{{
  "score": 你认为合理的分数,
  "agreement": "agree/disagree",
  "reason": "审核理由"
}}""")
        ])

        chain = prompt | self.llm_verifier

        response = await asyncio.to_thread(
            chain.invoke,
            {
                "question": question.get('content', ''),
                "correct_answer": question.get('correct_answer', ''),
                "user_answer": user_answer,
                "initial_score": initial_result.get('score', 0),
                "initial_feedback": initial_result.get('feedback', '')
            }
        )

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return initial_result

    async def _grade_code_question(
            self,
            question: Dict[str, Any],
            user_code: str
    ) -> GradingResult:
        """Grade code question by running test cases"""

        test_cases = question.get('test_cases', [])
        language = question.get('programming_language', 'python')

        test_results = []
        passed_tests = 0

        for i, test_case in enumerate(test_cases):
            try:
                result = await self._run_code(
                    user_code,
                    test_case.get('input', ''),
                    language
                )

                expected = str(test_case.get('expected_output', '')).strip()
                actual = result.strip()
                passed = actual == expected

                if passed:
                    passed_tests += 1

                test_results.append({
                    "test_number": i + 1,
                    "input": test_case.get('input', ''),
                    "expected": expected,
                    "actual": actual,
                    "passed": passed,
                    "is_hidden": test_case.get('is_hidden', False)
                })

            except Exception as e:
                test_results.append({
                    "test_number": i + 1,
                    "input": test_case.get('input', ''),
                    "error": str(e),
                    "passed": False,
                    "is_hidden": test_case.get('is_hidden', False)
                })

        total_tests = len(test_cases)
        score = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        is_correct = score >= 60

        # Get code analysis from LLM
        code_analysis = await self._analyze_code(question, user_code, test_results)

        return GradingResult(
            question_id=question.get('id', question.get('_id', '')),
            is_correct=is_correct,
            score=score,
            user_answer=user_code,
            correct_answer=question.get('correct_answer', ''),
            feedback=f"通过 {passed_tests}/{total_tests} 个测试用例",
            explanation=question.get('explanation', ''),
            improvement_suggestions=code_analysis.get('suggestions', []),
            weak_points_identified=code_analysis.get('weak_points', []),
            recommended_topics=question.get('knowledge_points', []),
            test_results=test_results,
            code_analysis=code_analysis.get('analysis', '')
        )

    async def _run_code(
            self,
            code: str,
            input_data: str,
            language: str
    ) -> str:
        """Run code in sandboxed environment"""

        if language.lower() != 'python':
            raise ValueError(f"Unsupported language: {language}")

        with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.py',
                delete=False
        ) as f:
            f.write(code)
            temp_file = f.name

        try:
            result = subprocess.run(
                ['python3', temp_file],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=10,  # 10 second timeout
                cwd=tempfile.gettempdir()
            )

            if result.returncode != 0:
                raise RuntimeError(result.stderr)

            return result.stdout

        except subprocess.TimeoutExpired:
            raise RuntimeError("代码执行超时(>10秒)")
        finally:
            os.unlink(temp_file)

    async def _analyze_code(
            self,
            question: Dict[str, Any],
            user_code: str,
            test_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze code quality and provide suggestions"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个代码审查专家。分析学生的代码并提供改进建议。

关注点：
1. 代码正确性
2. 代码风格
3. 效率
4. 可读性

返回JSON格式"""),
            ("human", """题目: {question}
参考答案: {correct_answer}
学生代码:
```
{user_code}
```

测试结果: {test_results}

请分析代码，返回JSON：
{{
  "analysis": "代码分析",
  "strengths": ["优点"],
  "issues": ["问题"],
  "suggestions": ["改进建议"],
  "weak_points": ["薄弱的知识点"]
}}""")
        ])

        chain = prompt | self.llm

        response = await asyncio.to_thread(
            chain.invoke,
            {
                "question": question.get('content', ''),
                "correct_answer": question.get('correct_answer', ''),
                "user_code": user_code,
                "test_results": json.dumps(test_results, ensure_ascii=False)
            }
        )

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {
                "analysis": "无法分析代码",
                "suggestions": [],
                "weak_points": []
            }

    async def grade_batch(
            self,
            questions_and_answers: List[Dict[str, Any]],
            knowledge_base_id: str = None
    ) -> List[GradingResult]:
        """Grade multiple answers"""

        tasks = [
            self.grade_answer(
                qa['question'],
                qa['user_answer'],
                knowledge_base_id
            )
            for qa in questions_and_answers
        ]

        return await asyncio.gather(*tasks)


# Global instance
grading_service = GradingService()