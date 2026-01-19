
"""
File upload routes
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from typing import List
import os
import uuid
import aiofiles
from datetime import datetime
from bson import ObjectId

from ..config import settings
from ..models.knowledge import Document, DocumentStatus, DocumentType, KnowledgeBase, KnowledgeBaseCreate
from ..services.file_parser import FileParserService
from ..services.rag_service import rag_service
from ..services.knowledge_graph import knowledge_graph_service
from .auth import get_current_active_user

router = APIRouter(prefix="/upload", tags=["upload"])

# Database connection (will be set in main.py)
db = None


def set_database(database):
    """Set the database instance"""
    global db
    db = database


def get_document_type(filename: str) -> DocumentType:
    """Get document type from filename"""
    ext = os.path.splitext(filename)[1].lower()
    type_map = {
        '.pdf': DocumentType.PDF,
        '.txt': DocumentType.TEXT,
        '.docx': DocumentType.DOCX,
        '.doc': DocumentType.DOCX,
        '.png': DocumentType.IMAGE,
        '.jpg': DocumentType.IMAGE,
        '.jpeg': DocumentType.IMAGE
    }
    return type_map.get(ext, DocumentType.TEXT)


async def process_document(document_id: str, knowledge_base_id: str, user_id: str):
    """Background task to process uploaded document"""
    try:
        print(f"[Process] Starting document processing: {document_id}")
        
        # Get document
        doc = await db.documents.find_one({"_id": ObjectId(document_id)})
        if not doc:
            print(f"[Process] Document not found: {document_id}")
            return

        # Update status to processing
        await db.documents.update_one(
            {"_id": ObjectId(document_id)},
            {"$set": {"status": DocumentStatus.PROCESSING.value}}
        )
        print(f"[Process] Status updated to PROCESSING")

        # Parse file
        try:
            content, page_count = await FileParserService.parse_file(
                doc["file_path"],
                doc["original_filename"]
            )
            print(f"[Process] File parsed successfully, pages: {page_count}, content length: {len(content)}")
        except Exception as e:
            print(f"[Process] File parsing failed: {e}")
            await db.documents.update_one(
                {"_id": ObjectId(document_id)},
                {
                    "$set": {
                        "status": DocumentStatus.FAILED.value,
                        "error_message": f"File parsing failed: {str(e)}"
                    }
                }
            )
            return

        # Update document with content
        await db.documents.update_one(
            {"_id": ObjectId(document_id)},
            {
                "$set": {
                    "content": content,
                    "page_count": page_count,
                    "processed_at": datetime.utcnow()
                }
            }
        )

        # Create chunks
        chunks = FileParserService.chunk_text(content)
        print(f"[Process] Created {len(chunks)} chunks")

        # Store chunks in database
        chunk_docs = []
        for i, chunk in enumerate(chunks):
            chunk_doc = {
                "knowledge_base_id": knowledge_base_id,
                "document_id": document_id,
                "content": chunk,
                "chunk_index": i,
                "created_at": datetime.utcnow()
            }
            chunk_docs.append(chunk_doc)

        if chunk_docs:
            await db.knowledge_chunks.insert_many(chunk_docs)
            print(f"[Process] Stored {len(chunk_docs)} chunks in database")

        # Add to FAISS index
        try:
            documents = [{"content": chunk, "metadata": {"document_id": document_id}} for chunk in chunks]
            await rag_service.add_documents_to_index(knowledge_base_id, documents)
            print(f"[Process] Added documents to FAISS index")
        except Exception as e:
            print(f"[Process] Error adding to RAG index (non-fatal): {e}")

        # Update knowledge base stats
        await db.knowledge_bases.update_one(
            {"_id": ObjectId(knowledge_base_id)},
            {
                "$inc": {"total_chunks": len(chunks)},
                "$set": {"is_indexed": True, "updated_at": datetime.utcnow()}
            }
        )
        print(f"[Process] Updated knowledge base stats")

        # Extract knowledge points using LLM
        try:
            from langchain_openai import ChatOpenAI
            
            api_key = settings.OPENAI_API_KEY
            base_url = settings.OPENAI_BASE_URL if settings.OPENAI_BASE_URL else "https://api.openai.com/v1"

            if api_key:
                print(f"[Process] Extracting knowledge graph using model: {settings.OPENAI_MODEL}")
                llm = ChatOpenAI(
                    api_key=api_key,
                    base_url=base_url,
                    model=settings.OPENAI_MODEL,
                    temperature=0.3,
                    default_headers={
                        "HTTP-Referer": "http://localhost:3000",
                        "X-Title": "Learning Assessment System"
                    }
                )
                # 限制内容长度
                extraction_content = content[:12000]
                
                await knowledge_graph_service.extract_and_create_knowledge_points(
                    knowledge_base_id, user_id, extraction_content, llm
                )
                print(f"[Process] Knowledge points extracted")
            else:
                print("[Process] Skipping knowledge graph: No API Key configured")
                
        except Exception as e:
            print(f"[Process] Error extracting knowledge points (non-fatal): {e}")
            import traceback
            traceback.print_exc()

        # 最终更新状态为 COMPLETED
        await db.documents.update_one(
            {"_id": ObjectId(document_id)},
            {"$set": {"status": DocumentStatus.COMPLETED.value}}
        )
        print(f"[Process] Document processing completed: {document_id}")

    except Exception as e:
        print(f"[Process] Document processing failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Update status to failed
        await db.documents.update_one(
            {"_id": ObjectId(document_id)},
            {
                "$set": {
                    "status": DocumentStatus.FAILED.value,
                    "error_message": str(e)
                }
            }
        )


@router.post("/knowledge-base")
async def create_knowledge_base(
        kb: KnowledgeBaseCreate,
        current_user: dict = Depends(get_current_active_user)
):
    """Create a new knowledge base"""
    kb_doc = {
        "user_id": str(current_user["_id"]),
        "name": kb.name,
        "description": kb.description,
        "category": kb.category,
        "tags": kb.tags,
        "document_ids": [],
        "total_documents": 0,
        "total_chunks": 0,
        "knowledge_point_ids": [],
        "total_knowledge_points": 0,
        "total_questions_generated": 0,
        "total_practice_sessions": 0,
        "is_indexed": False,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    result = await db.knowledge_bases.insert_one(kb_doc)

    return {
        "id": str(result.inserted_id),
        "name": kb.name,
        "message": "Knowledge base created successfully"
    }


@router.get("/knowledge-bases")
async def list_knowledge_bases(current_user: dict = Depends(get_current_active_user)):
    """List all knowledge bases for current user"""
    cursor = db.knowledge_bases.find({"user_id": str(current_user["_id"])})
    knowledge_bases = []

    async for kb in cursor:
        knowledge_bases.append({
            "id": str(kb["_id"]),
            "name": kb["name"],
            "description": kb.get("description"),
            "category": kb.get("category"),
            "tags": kb.get("tags", []),
            "total_documents": kb.get("total_documents", 0),
            "total_chunks": kb.get("total_chunks", 0),
            "is_indexed": kb.get("is_indexed", False),
            "created_at": kb.get("created_at"),
            "updated_at": kb.get("updated_at")
        })

    return knowledge_bases


@router.get("/knowledge-base/{kb_id}")
async def get_knowledge_base(
        kb_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get knowledge base details"""
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(kb_id),
        "user_id": str(current_user["_id"])
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    # Get documents
    documents = []
    cursor = db.documents.find({"knowledge_base_id": kb_id})
    async for doc in cursor:
        documents.append({
            "id": str(doc["_id"]),
            "filename": doc["original_filename"],
            "status": doc.get("status"),
            "error_message": doc.get("error_message"),
            "page_count": doc.get("page_count"),
            "created_at": doc.get("created_at")
        })

    return {
        "id": str(kb["_id"]),
        "name": kb["name"],
        "description": kb.get("description"),
        "category": kb.get("category"),
        "tags": kb.get("tags", []),
        "documents": documents,
        "total_documents": kb.get("total_documents", 0),
        "total_chunks": kb.get("total_chunks", 0),
        "is_indexed": kb.get("is_indexed", False),
        "created_at": kb.get("created_at"),
        "updated_at": kb.get("updated_at")
    }


@router.delete("/knowledge-base/{kb_id}")
async def delete_knowledge_base(
        kb_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Delete a knowledge base and all its data"""
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(kb_id),
        "user_id": str(current_user["_id"])
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    try:
        # Delete in correct order to avoid foreign key issues
        
        # 1. Delete error records first
        await db.error_records.delete_many({"knowledge_base_id": kb_id})
        
        # 2. Delete questions
        await db.questions.delete_many({"knowledge_base_id": kb_id})
        
        # 3. Delete knowledge chunks
        await db.knowledge_chunks.delete_many({"knowledge_base_id": kb_id})
        
        # 4. Delete documents
        await db.documents.delete_many({"knowledge_base_id": kb_id})
        
        # 5. Delete knowledge points
        await db.knowledge_points.delete_many({"knowledge_base_id": kb_id})
        
        # 6. Delete conversations
        await db.conversations.delete_many({"knowledge_base_id": kb_id})
        
        # 7. Delete conversation archives
        await db.conversation_archives.delete_many({"knowledge_base_id": kb_id})
        
        # 8. Delete knowledge graph
        await knowledge_graph_service.delete_knowledge_base_graph(kb_id)
        
        # 9. Delete FAISS index
        await rag_service.delete_knowledge_base_index(kb_id)
        
        # 10. Finally delete knowledge base
        await db.knowledge_bases.delete_one({"_id": ObjectId(kb_id)})
        
        return {"message": "Knowledge base deleted successfully"}
    except Exception as e:
        print(f"Error deleting knowledge base: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete knowledge base: {str(e)}")
    


@router.post("/document/{kb_id}")
async def upload_document(
        kb_id: str,
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        current_user: dict = Depends(get_current_active_user)
):
    """Upload a document to knowledge base"""
    print(f"[Upload] Received file: {file.filename} for kb: {kb_id}")
    
    # Verify knowledge base exists
    kb = await db.knowledge_bases.find_one({
        "_id": ObjectId(kb_id),
        "user_id": str(current_user["_id"])
    })

    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    # Validate file extension
    ext = os.path.splitext(file.filename)[1].lower().lstrip('.')
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed types: {settings.ALLOWED_EXTENSIONS}"
        )

    # Read and check file size
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB"
        )

    # Save file
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4()}.{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, filename)

    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)
    
    print(f"[Upload] File saved to: {file_path}")

    # Create document record
    doc = {
        "user_id": str(current_user["_id"]),
        "knowledge_base_id": kb_id,
        "filename": filename,
        "original_filename": file.filename,
        "file_path": file_path,
        "file_size": len(content),
        "document_type": get_document_type(file.filename).value,
        "status": DocumentStatus.UPLOADING.value,
        "created_at": datetime.utcnow()
    }

    result = await db.documents.insert_one(doc)
    document_id = str(result.inserted_id)
    print(f"[Upload] Document record created: {document_id}")

    # Update knowledge base
    await db.knowledge_bases.update_one(
        {"_id": ObjectId(kb_id)},
        {
            "$push": {"document_ids": document_id},
            "$inc": {"total_documents": 1},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )

    # Process document in background
    background_tasks.add_task(
        process_document,
        document_id,
        kb_id,
        str(current_user["_id"])
    )
    print(f"[Upload] Background task scheduled for: {document_id}")

    return {
        "id": document_id,
        "filename": file.filename,
        "status": "uploading",
        "message": "Document uploaded and processing started"
    }


@router.get("/document/{doc_id}/status")
async def get_document_status(
        doc_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Get document processing status"""
    doc = await db.documents.find_one({
        "_id": ObjectId(doc_id),
        "user_id": str(current_user["_id"])
    })

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return {
        "id": str(doc["_id"]),
        "filename": doc["original_filename"],
        "status": doc.get("status"),
        "error_message": doc.get("error_message"),
        "page_count": doc.get("page_count"),
        "created_at": doc.get("created_at"),
        "processed_at": doc.get("processed_at")
    }


@router.delete("/document/{doc_id}")
async def delete_document(
        doc_id: str,
        current_user: dict = Depends(get_current_active_user)
):
    """Delete a document"""
    doc = await db.documents.find_one({
        "_id": ObjectId(doc_id),
        "user_id": str(current_user["_id"])
    })

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete file
    if os.path.exists(doc["file_path"]):
        os.remove(doc["file_path"])

    # Delete chunks
    await db.knowledge_chunks.delete_many({"document_id": doc_id})

    # Update knowledge base
    kb_id = doc["knowledge_base_id"]
    chunk_count = await db.knowledge_chunks.count_documents({"document_id": doc_id})

    await db.knowledge_bases.update_one(
        {"_id": ObjectId(kb_id)},
        {
            "$pull": {"document_ids": doc_id},
            "$inc": {"total_documents": -1, "total_chunks": -chunk_count},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )

    # Delete document
    await db.documents.delete_one({"_id": ObjectId(doc_id)})

    return {"message": "Document deleted successfully"}
