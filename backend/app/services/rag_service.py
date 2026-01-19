# """
# RAG Service using LangChain and FAISS
# """
# import os
# from typing import List, Dict, Any, Optional
# from langchain_community.vectorstores import FAISS
# from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain.docstore.document import Document
# from langchain.prompts import PromptTemplate
# from langchain_openai import ChatOpenAI

# from ..config import settings

# class RAGService:
#     """Service for RAG operations"""

#     def __init__(self):
#         self.embeddings = None
#         self.conversation_llm = None
#         self._initialized = False
    
#     async def initialize(self):
#         """Initialize LLM and Embeddings"""
#         if self._initialized:
#             return

#         # 1. 强制使用本地 HuggingFace Embedding (OpenRouter 不支持 embedding)
#         try:
#             print("Initializing Local Embeddings (HuggingFace)...")
#             import os
#             # 设置国内镜像环境变量，防止下载超时
#             os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
            
#             self.embeddings = HuggingFaceEmbeddings(
#                 model_name="sentence-transformers/all-MiniLM-L6-v2",
#                 model_kwargs={'device': 'cpu'},
#                 encode_kwargs={'normalize_embeddings': True}
#             )
#         except Exception as e:
#             print(f"Failed to load local embeddings: {e}")
#             raise e

#         # 2. 初始化 LLM (使用 OpenRouter)
#         if settings.OPENAI_API_KEY:
#             self.conversation_llm = ChatOpenAI(
#                 openai_api_key=settings.OPENAI_API_KEY,
#                 openai_api_base=settings.OPENAI_BASE_URL, # 关键：指定 OpenRouter 地址
#                 model_name=settings.OPENAI_MODEL,
#                 temperature=0.7,
#                 default_headers={
#                     "HTTP-Referer": "https://github.com/cutebabe", # OpenRouter 推荐
#                     "X-Title": settings.APP_NAME
#                 }
#             )
        
#         self._initialized = True

#     # async def initialize(self):
#     #     """Initialize LLM and Embeddings"""
#     #     if self._initialized:
#     #         return

#     #     # 1. 初始化 Embedding (使用本地模型)
#     #     try:
#     #         print("Initializing Local Embeddings (HuggingFace)...")
#     #         # 使用国内镜像加速下载
#     #         os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
#     #         self.embeddings = HuggingFaceEmbeddings(
#     #             model_name="all-MiniLM-L6-v2",
#     #             model_kwargs={'device': 'cpu'},
#     #             encode_kwargs={'normalize_embeddings': True}
#     #         )
#     #     except Exception as e:
#     #         print(f"Failed to load local embeddings: {e}")
#     #         raise e

#     #     # 2. 初始化 LLM (用于对话)
#     #     if settings.OPENAI_API_KEY:
#     #         self.conversation_llm = ChatOpenAI(
#     #             openai_api_key=settings.OPENAI_API_KEY,
#     #             openai_api_base=settings.OPENAI_BASE_URL,
#     #             model_name=settings.OPENAI_MODEL,
#     #             temperature=0.7
#     #         )
        
#     #     self._initialized = True

#     async def create_knowledge_base_index(
#             self,
#             knowledge_base_id: str,
#             documents: List[Dict[str, Any]]
#     ) -> str:
#         """Create FAISS index for a knowledge base"""
#         await self.initialize()

#         langchain_docs = []
#         for doc in documents:
#             langchain_docs.append(Document(
#                 page_content=doc['content'],
#                 metadata=doc.get('metadata', {})
#             ))

#         text_splitter = RecursiveCharacterTextSplitter(
#             chunk_size=settings.CHUNK_SIZE,
#             chunk_overlap=settings.CHUNK_OVERLAP,
#             separators=["\n\n", "\n", "。", ".", " ", ""]
#         )
#         split_docs = text_splitter.split_documents(langchain_docs)

#         if not split_docs:
#             return ""

#         # Create vector store
#         try:
#             vectorstore = FAISS.from_documents(split_docs, self.embeddings)
#             index_path = os.path.join(settings.FAISS_INDEX_PATH, knowledge_base_id)
#             vectorstore.save_local(index_path)
#             return index_path
#         except Exception as e:
#             print(f"Error creating index: {e}")
#             return ""

#     async def add_documents_to_index(
#             self,
#             knowledge_base_id: str,
#             documents: List[Dict[str, Any]]
#     ):
#         """Add documents to existing index"""
#         await self.initialize()
#         index_path = os.path.join(settings.FAISS_INDEX_PATH, knowledge_base_id)
        
#         langchain_docs = []
#         for doc in documents:
#             langchain_docs.append(Document(
#                 page_content=doc['content'],
#                 metadata=doc.get('metadata', {})
#             ))
            
#         if not langchain_docs:
#             return

#         if os.path.exists(index_path):
#             try:
#                 # 修复关键点：移除了 allow_dangerous_deserialization
#                 vectorstore = FAISS.load_local(index_path, self.embeddings)
#                 vectorstore.add_documents(langchain_docs)
#                 vectorstore.save_local(index_path)
#             except Exception as e:
#                 print(f"Error loading index, creating new: {e}")
#                 await self.create_knowledge_base_index(knowledge_base_id, documents)
#         else:
#             await self.create_knowledge_base_index(knowledge_base_id, documents)

#     async def search(self, knowledge_base_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
#         """Search similar content"""
#         await self.initialize()
        
#         index_path = os.path.join(settings.FAISS_INDEX_PATH, knowledge_base_id)
#         if not os.path.exists(index_path):
#             print(f"Index not found at {index_path}")
#             return []
            
#         try:
#             # 修复关键点：移除了 allow_dangerous_deserialization
#             vectorstore = FAISS.load_local(index_path, self.embeddings)
#             docs = vectorstore.similarity_search(query, k=top_k)
#             return [{"content": d.page_content, "metadata": d.metadata} for d in docs]
#         except Exception as e:
#             print(f"Search error in rag_service: {e}")
#             return []

#     async def delete_knowledge_base_index(self, knowledge_base_id: str):
#         """Delete index"""
#         import shutil
#         index_path = os.path.join(settings.FAISS_INDEX_PATH, knowledge_base_id)
#         if os.path.exists(index_path):
#             shutil.rmtree(index_path)

#     async def generate_with_context(self, query: str, context: List[str], system_prompt: str = None) -> str:
#         """Generate answer using LLM with context"""
#         await self.initialize()
#         if not self.conversation_llm:
#             return "AI service not initialized"

#         context_str = "\n\n".join(context)
#         messages = [
#             {"role": "system", "content": system_prompt or "You are a helpful assistant."},
#             {"role": "user", "content": f"Context: {context_str}\n\nQuestion: {query}"}
#         ]
#         response = await self.conversation_llm.ainvoke(messages)
#         return response.content

# rag_service = RAGService()
import os
import shutil
from typing import List, Dict, Any
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from ..config import settings

class RAGService:
    def __init__(self):
        self.embeddings = None
        self.index_path = settings.FAISS_INDEX_PATH
        self._initialized = False

    async def initialize(self):
        """Initialize RAG service with Local Embeddings"""
        if self._initialized:
            return

        try:
            print("Initializing Local Embeddings (HuggingFace)...")
            # 强制设置国内镜像
            os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
            
            # 使用本地轻量级模型，完全不需要 API Key
            self.embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            self._initialized = True
            print("Local Embeddings initialized successfully")
        except Exception as e:
            print(f"Failed to load Embeddings: {e}")
            # 如果本地模型失败，不要抛出致命错误，防止服务崩溃
            pass

    # async def add_documents_to_index(self, knowledge_base_id: str, documents: List[Dict[str, Any]]):
    #     """Add documents to FAISS index"""
    #     if not self.embeddings:
    #         await self.initialize()

    #     if not self.embeddings:
    #         print("Embeddings not initialized, skipping indexing")
    #         return

    #     kb_index_path = os.path.join(self.index_path, knowledge_base_id)
        
    #     docs = [
    #         Document(page_content=d["content"], metadata=d.get("metadata", {}))
    #         for d in documents
    #     ]
        
    #     if not docs:
    #         return

    #     try:
    #         if os.path.exists(kb_index_path):
    #             try:
    #                 # 尝试加载现有索引
    #                 vector_store = FAISS.load_local(
    #                     kb_index_path, 
    #                     self.embeddings,
    #                     allow_dangerous_deserialization=True
    #                 )
    #                 vector_store.add_documents(docs)
    #             except Exception:
    #                 # 如果加载失败（比如维度不匹配），则删除重建
    #                 print(f"Index corrupted or dimension mismatch, rebuilding {knowledge_base_id}")
    #                 shutil.rmtree(kb_index_path)
    #                 vector_store = FAISS.from_documents(docs, self.embeddings)
    #         else:
    #             # 创建新索引
    #             vector_store = FAISS.from_documents(docs, self.embeddings)
            
    #         # 保存索引
    #         vector_store.save_local(kb_index_path)
    #         print(f"Successfully indexed {len(docs)} chunks for KB {knowledge_base_id}")
            
    #     except Exception as e:
    #         print(f"Error updating FAISS index: {e}")
    async def add_documents_to_index(self, knowledge_base_id: str, documents: List[Dict[str, Any]]):
        """Add documents to FAISS index"""
        if not self.embeddings:
            await self.initialize()

        if not self.embeddings:
            print("Embeddings not initialized, skipping indexing")
            return

        kb_index_path = os.path.join(self.index_path, knowledge_base_id)
        
        docs = [
            Document(page_content=d["content"], metadata=d.get("metadata", {}))
            for d in documents
        ]
        
        if not docs:
            return

        try:
            if os.path.exists(kb_index_path):
                try:
                    # 尝试加载现有索引
                    vector_store = FAISS.load_local(
                        kb_index_path, 
                        self.embeddings,
                        allow_dangerous_deserialization=True
                    )
                    vector_store.add_documents(docs)
                except Exception:
                    # 如果加载失败（比如维度不匹配），则删除重建
                    print(f"Index corrupted or dimension mismatch, rebuilding {knowledge_base_id}")
                    shutil.rmtree(kb_index_path)
                    vector_store = FAISS.from_documents(docs, self.embeddings)
            else:
                # 创建新索引
                vector_store = FAISS.from_documents(docs, self.embeddings)
            
            # 保存索引
            vector_store.save_local(kb_index_path)
            print(f"Successfully indexed {len(docs)} chunks for KB {knowledge_base_id}")
            
        except Exception as e:
            print(f"Error updating FAISS index: {e}")

    # async def search(self, knowledge_base_id: str, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
    #     if not self.embeddings:
    #         await self.initialize()

    #     kb_index_path = os.path.join(self.index_path, knowledge_base_id)
        
    #     if not os.path.exists(kb_index_path):
    #         return []
            
    #     try:
    #         vector_store = FAISS.load_local(
    #             kb_index_path, 
    #             self.embeddings,
    #             allow_dangerous_deserialization=True
    #         )
    #         docs = vector_store.similarity_search(query, k=top_k)
    #         return [{"content": d.page_content, "metadata": d.metadata} for d in docs]
    #     except Exception as e:
    #         print(f"Error searching FAISS index: {e}")
    #         return []
    async def search(self, knowledge_base_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search similar content"""
        await self.initialize()

        if not self.embeddings:
            print("Embeddings not initialized")
            return []

        index_path = os.path.join(settings.FAISS_INDEX_PATH, knowledge_base_id)
        if not os.path.exists(index_path):
            print(f"Index not found at {index_path}")
            return []
            
        try:
            # 修复关键点：添加 allow_dangerous_deserialization 参数
            vectorstore = FAISS.load_local(index_path, self.embeddings, allow_dangerous_deserialization=True)
            docs = vectorstore.similarity_search(query, k=top_k)
            return [{"content": d.page_content, "metadata": d.metadata} for d in docs]
        except Exception as e:
            print(f"Search error in rag_service: {e}")
            return [] 
    # 添加 generate_with_context 方法以修复 chat 报错
    async def generate_with_context(self, query: str, context: List[str], system_prompt: str = ""):
        # 这里只是简单的 prompt 组装，实际调用 LLM 的地方在 chat 路由
        context_str = "\n\n".join(context)
        return f"{system_prompt}\n\n基于以下上下文回答:\n{context_str}\n\n问题: {query}"
    async def delete_knowledge_base_index(self, knowledge_base_id: str):
        """Delete index"""
        import shutil
        index_path = os.path.join(settings.FAISS_INDEX_PATH, knowledge_base_id)
        if os.path.exists(index_path):
            shutil.rmtree(index_path)
rag_service = RAGService()