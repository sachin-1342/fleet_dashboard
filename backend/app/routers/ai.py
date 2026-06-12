import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from ..services import advisor
from ..services.llm import LLMError

router = APIRouter(prefix="/api/ai", tags=["ai"])

@router.get("/recommendations")
def list_recs(db: Session = Depends(get_db)):
    recs = db.query(advisor.AIRecommendation).order_by(advisor.AIRecommendation.severity).all()
    return [{
        "id": r.id, "title": r.title, "recommendation": r.recommendation,
        "asset_ids": json.loads(r.asset_ids), "severity": r.severity,
        "category": r.category, "rationale": r.rationale,
        "provider": r.provider, "model": r.model,
        "context_digest": r.context_digest,
        "created_at": str(r.created_at),
    } for r in recs]

@router.post("/recommendations/run")
def run_advisor(db: Session = Depends(get_db)):
    try:
        recs = advisor.generate(db)
    except LLMError as e:
        raise HTTPException(502, str(e))
    except json.JSONDecodeError:
        raise HTTPException(502, "LLM returned non-JSON output; try again")
    return {"generated": len(recs)}
