from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import StatsOut

router = APIRouter(tags=["stats"])

# :user_id is a bound parameter. The value is sent separately from the SQL,
# which prevents SQL injection.
OVERVIEW_SQL = text("""
    SELECT
        (SELECT COUNT(*) FROM documents WHERE user_id = :user_id) AS document_count,
        (SELECT MAX(activity.created_at) FROM (
            SELECT created_at FROM documents WHERE user_id = :user_id
            UNION ALL
            SELECT s.created_at FROM summaries s
            JOIN documents d ON d.id = s.document_id
            WHERE d.user_id = :user_id
            UNION ALL
            SELECT q.created_at FROM questions q
            JOIN documents d ON d.id = q.document_id
            WHERE d.user_id = :user_id
        ) AS activity) AS last_activity
""")

# LEFT JOIN keeps documents that have no questions; they get a count of 0.
QUESTIONS_PER_DOCUMENT_SQL = text("""
    SELECT d.id AS document_id, d.filename, COUNT(q.id) AS question_count
    FROM documents d
    LEFT JOIN questions q ON q.document_id = d.id
    WHERE d.user_id = :user_id
    GROUP BY d.id, d.filename
    ORDER BY question_count DESC, d.id DESC
""")


@router.get("/stats", response_model=StatsOut)
def get_stats(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    params = {"user_id": user.id}
    overview = db.execute(OVERVIEW_SQL, params).mappings().one()
    per_document = db.execute(QUESTIONS_PER_DOCUMENT_SQL, params).mappings().all()
    return {**overview, "questions_per_document": per_document}
