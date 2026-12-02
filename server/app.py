"""FastAPI Enterprise Server implementation for PulseChat-Studio."""
import os
import sys
import time
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

SERVER_DIR = Path(__file__).resolve().parent
WEB_CLIENT_DIR = SERVER_DIR.parent / "web_client"
sys.path.insert(0, str(SERVER_DIR))

from db import database
from core import context_manager, llm_router

app = FastAPI(title="PulseChat-Studio API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    model: Optional[str] = "llama-3.3-70b-versatile"
    api_key: Optional[str] = None

class CreateConversationRequest(BaseModel):
    title: Optional[str] = "New Conversation"
    model: Optional[str] = "llama-3.3-70b-versatile"

@app.get("/api/models")
def get_models():
    return llm_router.DEFAULT_MODELS

@app.get("/api/conversations")
def list_conversations():
    return database.list_conversations()

@app.post("/api/conversations")
def create_conversation(req: CreateConversationRequest):
    return database.create_conversation(req.title, req.model)

@app.get("/api/conversations/{conv_id}")
def get_conversation(conv_id: str):
    conv = database.get_conversation(conv_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv

@app.delete("/api/conversations/{conv_id}")
def delete_conversation(conv_id: str):
    database.delete_conversation(conv_id)
    return {"success": True}

@app.post("/api/chat/stream")
def stream_chat(req: ChatRequest):
    conv_id = req.conversation_id
    if not conv_id:
        conv = database.create_conversation(title=req.message[:30] or "Chat", model=req.model)
        conv_id = conv["id"]

    # Store user turn
    user_tokens = context_manager.count_tokens(req.message)
    database.add_message(conv_id, "user", req.message, tokens=user_tokens)

    # Context window optimization
    history = database.get_conversation(conv_id)["messages"]
    optimized = context_manager.optimize_context(history, max_tokens=4096)

    def event_generator():
        yield f"data: {json.dumps({'type': 'start', 'conversation_id': conv_id})}\n\n"
        start_time = time.time()
        full_text = []

        for chunk in llm_router.stream_llm(optimized, model=req.model, api_key=req.api_key):
            full_text.append(chunk)
            yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"

        latency = round((time.time() - start_time) * 1000, 2)
        complete_content = "".join(full_text)
        assistant_tokens = context_manager.count_tokens(complete_content)

        database.add_message(conv_id, "assistant", complete_content, tokens=assistant_tokens, latency_ms=latency)
        yield f"data: {json.dumps({'type': 'done', 'tokens': assistant_tokens, 'latency_ms': latency})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )

if WEB_CLIENT_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEB_CLIENT_DIR), html=True), name="static")
