from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from ai_agent.agent.core import run_agent

router = APIRouter(prefix="/api", tags=["agent"])

class ChatRequest(BaseModel):
    message: str
    chat_history: Optional[List[dict]] = []
    location: Optional[dict] = None  # {"lat": 39.9, "lng": 116.4}

class ChatResponse(BaseModel):
    type: str  # "text" | "action"
    content: Optional[str] = None
    action: Optional[str] = None
    params: Optional[dict] = None
    description: Optional[str] = None

@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        result = await run_agent(req.message, req.chat_history, req.location)
        return ChatResponse(
            type=result.get("type", "text"),
            content=result.get("content"),
            action=result.get("action"),
            params=result.get("params"),
            description=result.get("description"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
