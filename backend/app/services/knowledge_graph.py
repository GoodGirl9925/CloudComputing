"""
Knowledge Graph Service - Neo4j integration
"""
from typing import List, Dict, Any, Optional
from neo4j import AsyncGraphDatabase
import asyncio
from datetime import datetime
from ..config import settings


class KnowledgeGraphService:
    """Service for knowledge graph operations using Neo4j"""

    def __init__(self):
        self.driver = None
        self._initialized = False

    async def initialize(self):
        """Initialize Neo4j connection"""
        if self._initialized:
            return

        try:
            self.driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            self._initialized = True
        except Exception as e:
            print(f"Warning: Neo4j not available: {e}")
            # Continue without Neo4j - use fallback to MongoDB

    async def close(self):
        """Close Neo4j connection"""
        if self.driver:
            await self.driver.close()

    async def create_knowledge_point(
            self,
            knowledge_base_id: str,
            user_id: str,
            name: str,
            description: str,
            category: str = None,
            keywords: List[str] = None,
            parent_id: str = None
    ) -> str:
        """Create a knowledge point node"""
        if not self.driver:
            await self.initialize()

        if not self.driver:
            return None

        async with self.driver.session() as session:
            result = await session.run(
                """
                CREATE (kp:KnowledgePoint {
                    id: randomUUID(),
                    knowledge_base_id: $kb_id,
                    user_id: $user_id,
                    name: $name,
                    description: $description,
                    category: $category,
                    keywords: $keywords,
                    error_count: 0,
                    correct_count: 0,
                    mastery_level: 0.0,
                    created_at: datetime()
                })
                RETURN kp.id as id
                """,
                kb_id=knowledge_base_id,
                user_id=user_id,
                name=name,
                description=description,
                category=category or "",
                keywords=keywords or []
            )
            record = await result.single()

            if parent_id:
                # Create relationship to parent
                await session.run(
                    """
                    MATCH (child:KnowledgePoint {id: $child_id})
                    MATCH (parent:KnowledgePoint {id: $parent_id})
                    CREATE (child)-[:PART_OF]->(parent)
                    """,
                    child_id=record["id"],
                    parent_id=parent_id
                )

            return record["id"]

    async def create_relationship(
            self,
            source_id: str,
            target_id: str,
            relationship_type: str = "RELATED_TO"
    ):
        """Create relationship between knowledge points"""
        if not self.driver:
            return

        async with self.driver.session() as session:
            await session.run(
                f"""
                MATCH (source:KnowledgePoint {{id: $source_id}})
                MATCH (target:KnowledgePoint {{id: $target_id}})
                CREATE (source)-[:{relationship_type}]->(target)
                """,
                source_id=source_id,
                target_id=target_id
            )

    async def increment_error_count(
            self,
            knowledge_point_id: str
    ):
        """Increment error count for a knowledge point"""
        if not self.driver:
            return

        async with self.driver.session() as session:
            await session.run(
                """
                MATCH (kp:KnowledgePoint {id: $id})
                SET kp.error_count = kp.error_count + 1,
                    kp.mastery_level = CASE
                        WHEN kp.correct_count + kp.error_count + 1 > 0
                        THEN toFloat(kp.correct_count) / (kp.correct_count + kp.error_count + 1)
                        ELSE 0.0
                    END,
                    kp.last_practiced = datetime()
                RETURN kp
                """,
                id=knowledge_point_id
            )

    async def increment_correct_count(
            self,
            knowledge_point_id: str
    ):
        """Increment correct count for a knowledge point"""
        if not self.driver:
            return

        async with self.driver.session() as session:
            await session.run(
                """
                MATCH (kp:KnowledgePoint {id: $id})
                SET kp.correct_count = kp.correct_count + 1,
                    kp.mastery_level = CASE
                        WHEN kp.correct_count + kp.error_count + 1 > 0
                        THEN toFloat(kp.correct_count + 1) / (kp.correct_count + kp.error_count + 1)
                        ELSE 0.0
                    END,
                    kp.last_practiced = datetime()
                RETURN kp
                """,
                id=knowledge_point_id
            )

    async def get_knowledge_graph(
            self,
            knowledge_base_id: str,
            user_id: str = None
    ) -> Dict[str, Any]:
        """Get knowledge graph data for visualization"""
        if not self.driver:
            return {"nodes": [], "edges": [], "total_nodes": 0, "total_edges": 0, "weak_points": []}

        async with self.driver.session() as session:
            # Get all nodes
            nodes_result = await session.run(
                """
                MATCH (kp:KnowledgePoint {knowledge_base_id: $kb_id})
                RETURN kp
                """,
                kb_id=knowledge_base_id
            )

            nodes = []
            weak_points = []
            async for record in nodes_result:
                node = dict(record["kp"])
                node_data = {
                    "id": node["id"],
                    "name": node["name"],
                    "description": node.get("description", ""),
                    "category": node.get("category", ""),
                    "error_count": node.get("error_count", 0),
                    "correct_count": node.get("correct_count", 0),
                    "mastery_level": node.get("mastery_level", 0.0),
                    "size": 20 + node.get("error_count", 0) * 2,
                    "color": self._get_color_by_mastery(
                        node.get("mastery_level", 0.0),
                        node.get("error_count", 0)
                    )
                }
                nodes.append(node_data)

                if node.get("error_count", 0) >= 3:
                    weak_points.append(node["id"])

            # Get all relationships
            edges_result = await session.run(
                """
                MATCH (source:KnowledgePoint {knowledge_base_id: $kb_id})
                      -[r]->(target:KnowledgePoint {knowledge_base_id: $kb_id})
                RETURN source.id as source, target.id as target, type(r) as relationship
                """,
                kb_id=knowledge_base_id
            )

            edges = []
            async for record in edges_result:
                edges.append({
                    "source": record["source"],
                    "target": record["target"],
                    "relationship": record["relationship"]
                })

            return {
                "nodes": nodes,
                "edges": edges,
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "weak_points": weak_points
            }

    def _get_color_by_mastery(self, mastery_level: float, error_count: int) -> str:
        """Get node color based on mastery level and errors"""
        if error_count >= 5:
            return "#f44336"  # Red - many errors
        elif error_count >= 3:
            return "#ff9800"  # Orange - some errors
        elif mastery_level >= 0.8:
            return "#4caf50"  # Green - mastered
        elif mastery_level >= 0.5:
            return "#2196f3"  # Blue - learning
        else:
            return "#9e9e9e"  # Grey - not practiced

    async def get_weak_points(
            self,
            knowledge_base_id: str,
            user_id: str,
            limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get top weak points sorted by error count"""
        if not self.driver:
            return []

        async with self.driver.session() as session:
            result = await session.run(
                """
                MATCH (kp:KnowledgePoint {knowledge_base_id: $kb_id})
                WHERE kp.error_count > 0
                RETURN kp
                ORDER BY kp.error_count DESC, kp.mastery_level ASC
                LIMIT $limit
                """,
                kb_id=knowledge_base_id,
                limit=limit
            )

            weak_points = []
            async for record in result:
                node = dict(record["kp"])
                total = node.get("error_count", 0) + node.get("correct_count", 0)
                weak_points.append({
                    "id": node["id"],
                    "name": node["name"],
                    "description": node.get("description", ""),
                    "error_count": node.get("error_count", 0),
                    "correct_count": node.get("correct_count", 0),
                    "error_rate": node.get("error_count", 0) / total if total > 0 else 0,
                    "mastery_level": node.get("mastery_level", 0.0)
                })

            return weak_points

    async def get_knowledge_point_detail(
            self,
            knowledge_point_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get detailed info about a knowledge point"""
        if not self.driver:
            return None

        async with self.driver.session() as session:
            # Get the node
            result = await session.run(
                """
                MATCH (kp:KnowledgePoint {id: $id})
                OPTIONAL MATCH (kp)-[:PART_OF]->(parent:KnowledgePoint)
                OPTIONAL MATCH (child:KnowledgePoint)-[:PART_OF]->(kp)
                OPTIONAL MATCH (kp)-[:RELATED_TO]-(related:KnowledgePoint)
                RETURN kp,
                       parent.id as parent_id, parent.name as parent_name,
                       collect(DISTINCT {id: child.id, name: child.name}) as children,
                       collect(DISTINCT {id: related.id, name: related.name}) as related
                """,
                id=knowledge_point_id
            )

            record = await result.single()
            if not record:
                return None

            node = dict(record["kp"])
            return {
                "id": node["id"],
                "name": node["name"],
                "description": node.get("description", ""),
                "category": node.get("category", ""),
                "keywords": node.get("keywords", []),
                "error_count": node.get("error_count", 0),
                "correct_count": node.get("correct_count", 0),
                "mastery_level": node.get("mastery_level", 0.0),
                "parent": {
                    "id": record["parent_id"],
                    "name": record["parent_name"]
                } if record["parent_id"] else None,
                "children": [c for c in record["children"] if c["id"]],
                "related": [r for r in record["related"] if r["id"]]
            }

    async def extract_and_create_knowledge_points(
            self,
            knowledge_base_id: str,
            user_id: str,
            content: str,
            llm
    ) -> List[str]:
        """Extract knowledge points from content using LLM and create nodes"""
        from langchain_core.prompts import ChatPromptTemplate
        import json

        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个知识图谱专家。从文本中提取知识点并建立关系。

返回JSON格式的知识点列表"""),
            ("human", """从以下内容提取知识点：

{content}

返回JSON格式：
{{
  "knowledge_points": [
    {{
      "name": "知识点名称",
      "description": "简要描述",
      "category": "分类",
      "keywords": ["关键词"],
      "related_to": ["其他相关知识点名称"]
    }}
  ]
}}""")
        ])

        chain = prompt | llm

        # response = await asyncio.to_thread(
        #     chain.invoke,
        #     {"content": content[:5000]}  # Limit content length
        # )

        # try:
        #     content_str = response.content
        #     if "```json" in content_str:
        #         content_str = content_str.split("```json")[1].split("```")[0]
        #     elif "```" in content_str:
        #         content_str = content_str.split("```")[1].split("```")[0]

        #     data = json.loads(content_str)
        #     knowledge_points = data.get("knowledge_points", [])
        response = await asyncio.to_thread(
            chain.invoke,
            {"content": content}  # Limit content length
        )

        try:
            content_str = response.content
            # 更鲁棒的JSON清理
            cleaned_json = re.sub(r'```json\s*|\s*```', '', content_str.strip())

            data = json.loads(cleaned_json)
            knowledge_points = data.get("knowledge_points", [])
            # Create nodes
            created_ids = []
            name_to_id = {}

            for kp in knowledge_points:
                kp_id = await self.create_knowledge_point(
                    knowledge_base_id=knowledge_base_id,
                    user_id=user_id,
                    name=kp["name"],
                    description=kp.get("description", ""),
                    category=kp.get("category"),
                    keywords=kp.get("keywords", [])
                )
                if kp_id:
                    created_ids.append(kp_id)
                    name_to_id[kp["name"]] = kp_id

            # Create relationships
            for kp in knowledge_points:
                source_id = name_to_id.get(kp["name"])
                if source_id:
                    for related_name in kp.get("related_to", []):
                        target_id = name_to_id.get(related_name)
                        if target_id:
                            await self.create_relationship(
                                source_id, target_id, "RELATED_TO"
                            )

            return created_ids

        except:
            return []

    async def delete_knowledge_base_graph(self, knowledge_base_id: str):
        """Delete all nodes and relationships for a knowledge base"""
        if not self.driver:
            return

        async with self.driver.session() as session:
            await session.run(
                """
                MATCH (kp:KnowledgePoint {knowledge_base_id: $kb_id})
                DETACH DELETE kp
                """,
                kb_id=knowledge_base_id
            )


# Global instance
knowledge_graph_service = KnowledgeGraphService()
