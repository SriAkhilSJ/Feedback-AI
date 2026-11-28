from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
from app.schemas.chatbot import ChatQuery, ChatResponse, ChatConversationResponse, ChatSource
from app.services.chatbot_service import ChatbotService
from app.services.data_store import RECORDS_STORE, ISSUES_STORE, DATASETS_STORE
from app.routes.analysis import fetch_records_and_meta

router = APIRouter(prefix="/chatbot", tags=["AI Chatbot (RAG Assistant)"])

CONVERSATIONS = [
    {
        "id": "conv-demo-01",
        "workspace_id": "ws-enterprise-01",
        "title": "September vs November Infrastructure Audit",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
]

@router.post("/query", response_model=ChatResponse)
async def query_chatbot(query: ChatQuery):
    """
    RAG Assistant query: Retrieves historical feedback records,
    calculates accurate database statistics, and generates grounded answer with evidence citations.
    """
    now = datetime.utcnow()
    # Prefer the persistent store so a chat answer never double-counts the
    # auto-seeded in-memory cohorts on top of records uploaded to Supabase.
    records, issues, datasets = fetch_records_and_meta(query.workspace_id)
    answer_res = ChatbotService.answer_query(
        query=query.message,
        workspace_id=query.workspace_id,
        records=records,
        issues=issues,
        datasets={d["id"]: d for d in datasets},
    )

    sources = [
        ChatSource(
            id=s["id"],
            type=s["type"],
            snippet=s["snippet"],
            similarity=0.92
        )
        for s in answer_res.get("sources_cited", [])
    ]

    return ChatResponse(
        conversation_id=query.conversation_id or f"conv-{int(now.timestamp())}",
        reply=answer_res["reply"],
        sources_cited=sources,
        structured_data={"total_records_searched": len(records)},
        created_at=now
    )

@router.get("/conversations", response_model=List[ChatConversationResponse])
async def list_conversations(workspace_id: str):
    """List historical chatbot conversation sessions"""
    return [
        ChatConversationResponse(
            id=c["id"],
            workspace_id=c["workspace_id"],
            title=c["title"],
            created_at=datetime.fromisoformat(c["created_at"]),
            updated_at=datetime.fromisoformat(c["updated_at"])
        )
        for c in CONVERSATIONS
    ]
