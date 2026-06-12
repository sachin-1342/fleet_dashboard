"""RAG layer — embeddings + retrieval for the unstructured lane.

Corpus: workflow steps, KPI definitions, decision rules, recommendations — the
client's operating knowledge. Embedded once (python -m app.services.rag), searched
at question time.

Storage: pgvector column on Postgres (real <=> cosine ops), JSON text + numpy
cosine fallback on SQLite. Same API either way.
"""
import json
import urllib.request
import numpy as np
from sqlalchemy import String, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, Session
from ..db import Base
from ..config import settings
from .. import models
from .llm import LLMError

IS_PG = settings.database_url.startswith("postgresql")
if IS_PG:
    from pgvector.sqlalchemy import Vector


class DocChunk(Base):
    __tablename__ = "doc_chunks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String)      # workflow_step | kpi_definition | rule | recommendation
    ref_id: Mapped[str] = mapped_column(String)      # row id in the source table — the citation link
    content: Mapped[str] = mapped_column(Text)
    if IS_PG:
        embedding: Mapped[list] = mapped_column(Vector(settings.embed_dim))
    else:
        embedding: Mapped[str] = mapped_column(Text)  # JSON list fallback


def embed(texts: list[str]) -> list[list[float]]:
    """Gemini embedding API (free tier). Batch endpoint."""
    if not settings.gemini_api_key:
        raise LLMError("GEMINI_API_KEY not set — embeddings need it")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{settings.embed_model}:batchEmbedContents?key={settings.gemini_api_key}")
    payload = {"requests": [{
        "model": f"models/{settings.embed_model}",
        "content": {"parts": [{"text": t}]},
        "outputDimensionality": settings.embed_dim,
    } for t in texts]}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise LLMError(f"embed HTTP {e.code}: {e.read().decode()[:300]}")
    return [e["values"] for e in data["embeddings"]]


def build_corpus(db: Session) -> list[tuple[str, str, str]]:
    """(source, ref_id, content) triples from the knowledge tables."""
    out = []
    for s in db.query(models.WorkflowStep).all():
        out.append(("workflow_step", str(s.step),
                    f"Workflow step {s.step} — {s.stage}. Owner: {s.owner}. Frequency: {s.frequency}. "
                    f"Inputs: {s.inputs}. Action: {s.action}. Decision rule: {s.decision_rule}. "
                    f"Output: {s.output}. Escalation: {s.escalation}."))
    for k in db.query(models.KpiDefinition).all():
        out.append(("kpi_definition", k.kpi,
                    f"KPI: {k.kpi}. Formula: {k.formula}. Green: {k.green}. Yellow: {k.yellow}. "
                    f"Red: {k.red}. Cadence: {k.cadence}. Owner: {k.owner}. Action when off-target: {k.action}."))
    for r in db.query(models.Rule).all():
        out.append(("rule", r.name,
                    f"Decision rule: {r.name} (entity: {r.entity}, severity: {r.severity}). "
                    f"Conditions ({r.logic.upper()}): {r.conditions}. Action: {r.message}. Owner: {r.owner}."))
    for rec in db.query(models.Recommendation).all():
        out.append(("recommendation", rec.rec_id,
                    f"Recommendation {rec.rec_id} ({rec.category}, {rec.priority}): {rec.finding} "
                    f"Action: {rec.recommended_action} Est. annual savings ${rec.estimated_annual_savings}, "
                    f"net Y1 ${rec.net_year_1_impact}, confidence {rec.confidence}%. "
                    f"Owner: {rec.owner}. Status: {rec.status}."))
    return out


def index_corpus(db: Session) -> int:
    corpus = build_corpus(db)
    vectors = embed([c for _, _, c in corpus])
    db.query(DocChunk).delete()
    for (source, ref_id, content), vec in zip(corpus, vectors):
        db.add(DocChunk(source=source, ref_id=ref_id, content=content,
                        embedding=vec if IS_PG else json.dumps(vec)))
    db.commit()
    return len(corpus)


def search(db: Session, query: str, k: int = 5) -> list[dict]:
    qvec = embed([query])[0]
    if IS_PG:
        rows = (db.query(DocChunk)
                .order_by(DocChunk.embedding.cosine_distance(qvec))
                .limit(k).all())
        return [{"source": r.source, "ref_id": r.ref_id, "content": r.content} for r in rows]
    # SQLite fallback: numpy cosine over the small corpus
    rows = db.query(DocChunk).all()
    if not rows:
        return []
    q = np.array(qvec)
    scored = []
    for r in rows:
        v = np.array(json.loads(r.embedding))
        sim = float(q @ v / (np.linalg.norm(q) * np.linalg.norm(v) + 1e-9))
        scored.append((sim, r))
    scored.sort(key=lambda x: -x[0])
    return [{"source": r.source, "ref_id": r.ref_id, "content": r.content}
            for _, r in scored[:k]]


if __name__ == "__main__":
    from ..db import SessionLocal, engine
    Base.metadata.create_all(engine)
    db = SessionLocal()
    n = index_corpus(db)
    print(f"indexed {n} chunks ({'pgvector' if IS_PG else 'sqlite fallback'})")
    db.close()
