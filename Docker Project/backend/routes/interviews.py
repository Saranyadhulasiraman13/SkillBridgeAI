"""
API routes for Mock Interview (Module 7).
Generates interview questions from the account's required technologies,
accepts descriptive associate answers, and allows trainers to score & review.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from backend.ai_engine import generate_interview_questions
from backend.database import get_connection
from backend.models import MockInterviewEvaluateIn, MockInterviewSubmitIn

router = APIRouter(prefix="/api/interviews", tags=["Mock Interviews"])


@router.get("/questions/{account_id}")
def get_interview_questions(account_id: int):
    """Return predefined technical interview questions tailored to the selected client account."""
    conn = get_connection()
    try:
        account = conn.execute("SELECT id, name FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Client account not found.")

        reqs = conn.execute(
            "SELECT technology, required_level FROM account_requirements WHERE account_id = ? ORDER BY id",
            (account_id,),
        ).fetchall()

        questions = generate_interview_questions([dict(r) for r in reqs])
        return {
            "account_id": account["id"],
            "account_name": account["name"],
            "questions": questions,
        }
    finally:
        conn.close()


@router.get("")
def list_interviews(associate_id: Optional[int] = Query(default=None)):
    """List mock interview submissions (optionally filtered by associate_id), including Q&A pairs."""
    conn = get_connection()
    try:
        if associate_id is not None:
            rows = conn.execute(
                """
                SELECT mi.*, a.name AS associate_name, a.email AS associate_email, acc.name AS account_name
                FROM mock_interviews mi
                JOIN associates a ON mi.associate_id = a.id
                JOIN accounts acc ON mi.account_id = acc.id
                WHERE mi.associate_id = ?
                ORDER BY mi.id DESC
                """,
                (associate_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT mi.*, a.name AS associate_name, a.email AS associate_email, acc.name AS account_name
                FROM mock_interviews mi
                JOIN associates a ON mi.associate_id = a.id
                JOIN accounts acc ON mi.account_id = acc.id
                ORDER BY mi.id DESC
                """
            ).fetchall()

        interviews = []
        for row in rows:
            item = dict(row)
            answers = conn.execute(
                "SELECT id, technology, question_text, associate_answer FROM mock_interview_answers WHERE interview_id = ? ORDER BY id",
                (row["id"],),
            ).fetchall()
            item["answers"] = [dict(ans) for ans in answers]
            interviews.append(item)
        return interviews
    finally:
        conn.close()


@router.post("/submit", status_code=status.HTTP_201_CREATED)
def submit_interview(payload: MockInterviewSubmitIn):
    """Submit descriptive mock interview answers for trainer review."""
    conn = get_connection()
    try:
        assoc = conn.execute("SELECT id, name FROM associates WHERE id = ?", (payload.associate_id,)).fetchone()
        if not assoc:
            raise HTTPException(status_code=404, detail="Associate not found.")

        account = conn.execute("SELECT id, name FROM accounts WHERE id = ?", (payload.account_id,)).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Client account not found.")

        now = datetime.now().isoformat(timespec="seconds")
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO mock_interviews (associate_id, account_id, status, score, trainer_feedback, created_at)
            VALUES (?, ?, 'Pending Review', 0.0, '', ?)
            """,
            (payload.associate_id, payload.account_id, now),
        )
        interview_id = cursor.lastrowid

        for ans in payload.answers:
            cursor.execute(
                """
                INSERT INTO mock_interview_answers (interview_id, technology, question_text, associate_answer)
                VALUES (?, ?, ?, ?)
                """,
                (interview_id, ans.technology.strip(), ans.question_text.strip(), ans.associate_answer.strip()),
            )

        conn.commit()
        return {
            "id": interview_id,
            "associate_id": payload.associate_id,
            "account_id": payload.account_id,
            "status": "Pending Review",
            "created_at": now,
        }
    finally:
        conn.close()


@router.put("/{interview_id}/evaluate")
def evaluate_interview(interview_id: int, payload: MockInterviewEvaluateIn):
    """Trainer evaluation endpoint: assign a score (0-100) and feedback."""
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM mock_interviews WHERE id = ?", (interview_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Mock interview not found.")

        now = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            """
            UPDATE mock_interviews
            SET status = 'Evaluated', score = ?, trainer_feedback = ?, evaluated_at = ?
            WHERE id = ?
            """,
            (payload.score, payload.trainer_feedback.strip(), now, interview_id),
        )
        conn.commit()
        return {
            "id": interview_id,
            "status": "Evaluated",
            "score": payload.score,
            "trainer_feedback": payload.trainer_feedback.strip(),
            "evaluated_at": now,
        }
    finally:
        conn.close()
