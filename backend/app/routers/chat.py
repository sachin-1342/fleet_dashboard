from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..services import chat
from ..services.llm import LLMError

router = APIRouter(prefix="/api", tags=["chat"])

class ChatIn(BaseModel):
    question: str

@router.post("/chat")
def ask(body: ChatIn, db: Session = Depends(get_db)):
    if not body.question.strip():
        raise HTTPException(400, "empty question")
    try:
        return chat.ask(db, body.question.strip())
    except LLMError as e:
        raise HTTPException(502, str(e))

@router.post("/rag/index")
def index(db: Session = Depends(get_db)):
    from ..services import rag
    try:
        n = rag.index_corpus(db)
    except LLMError as e:
        raise HTTPException(502, str(e))
    return {"indexed_chunks": n}
