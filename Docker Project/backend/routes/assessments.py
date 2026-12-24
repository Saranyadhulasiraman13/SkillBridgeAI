"""
API routes for Technical Assessment (Module 6).
Serves multiple-choice questions, grades submissions automatically,
returns explanations, and saves attempts/answers in SQLite.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from backend.database import get_connection
from backend.models import AssessmentSubmitIn

router = APIRouter(prefix="/api/assessments", tags=["Assessments"])


@router.get("/questions")
def get_assessment_questions(
    account_id: Optional[int] = Query(default=None),
    technology: Optional[str] = Query(default=None),
):
    """
    Fetch MCQ questions.
    - If technology is specified, filter by technology.
    - Else if account_id is specified, prioritize/filter questions matching that account's technologies
      (falling back to all questions if the account uses custom technologies with no seeded MCQs).
    Note: correct_option and explanation are omitted until submission.
    """
    conn = get_connection()
    try:
        if technology:
            rows = conn.execute(
                """
                SELECT id, technology, question_text, option_a, option_b, option_c, option_d
                FROM assessment_questions
                WHERE LOWER(technology) = LOWER(?)
                ORDER BY id
                """,
                (technology.strip(),),
            ).fetchall()
        elif account_id is not None:
            reqs = conn.execute(
                "SELECT technology FROM account_requirements WHERE account_id = ?",
                (account_id,),
            ).fetchall()
            techs = [r["technology"].strip().lower() for r in reqs]
            if techs:
                placeholders = ",".join("?" for _ in techs)
                rows = conn.execute(
                    f"""
                    SELECT id, technology, question_text, option_a, option_b, option_c, option_d
                    FROM assessment_questions
                    WHERE LOWER(technology) IN ({placeholders})
                    ORDER BY technology, id
                    """,
                    techs,
                ).fetchall()
            else:
                rows = []

            # Fallback to all questions if account has no matching MCQs
            if not rows:
                rows = conn.execute(
                    """
                    SELECT id, technology, question_text, option_a, option_b, option_c, option_d
                    FROM assessment_questions
                    ORDER BY technology, id
                    """
                ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, technology, question_text, option_a, option_b, option_c, option_d
                FROM assessment_questions
                ORDER BY technology, id
                """
            ).fetchall()

        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/submit", status_code=status.HTTP_201_CREATED)
def submit_assessment(payload: AssessmentSubmitIn):
    """Auto-grade an associate's MCQ submission, persist results, and return explanations."""
    conn = get_connection()
    try:
        assoc = conn.execute("SELECT id, name FROM associates WHERE id = ?", (payload.associate_id,)).fetchone()
        if not assoc:
            raise HTTPException(status_code=404, detail="Associate not found.")

        account = conn.execute("SELECT id, name, pass_mark FROM accounts WHERE id = ?", (payload.account_id,)).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Client account not found.")

        question_ids = [a.question_id for a in payload.answers]
        placeholders = ",".join("?" for _ in question_ids)
        q_rows = conn.execute(
            f"SELECT * FROM assessment_questions WHERE id IN ({placeholders})",
            question_ids,
        ).fetchall()
        q_map = {q["id"]: dict(q) for q in q_rows}

        if len(q_map) == 0:
            raise HTTPException(status_code=400, detail="No valid assessment questions found.")

        correct_count = 0
        graded_details = []

        for ans in payload.answers:
            q = q_map.get(ans.question_id)
            if not q:
                continue
            is_correct = ans.selected_option == q["correct_option"]
            if is_correct:
                correct_count += 1

            graded_details.append(
                {
                    "question_id": q["id"],
                    "technology": q["technology"],
                    "question_text": q["question_text"],
                    "selected_option": ans.selected_option,
                    "correct_option": q["correct_option"],
                    "is_correct": is_correct,
                    "explanation": q["explanation"],
                    "options": {
                        "A": q["option_a"],
                        "B": q["option_b"],
                        "C": q["option_c"],
                        "D": q["option_d"],
                    },
                }
            )

        total_questions = len(graded_details)
        score_percentage = round((correct_count / total_questions) * 100, 1) if total_questions > 0 else 0.0
        now = datetime.now().isoformat(timespec="seconds")

        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO assessment_attempts
            (associate_id, account_id, score_percentage, total_questions, correct_answers, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (payload.associate_id, payload.account_id, score_percentage, total_questions, correct_count, now),
        )
        attempt_id = cursor.lastrowid

        for item in graded_details:
            cursor.execute(
                """
                INSERT INTO assessment_answers (attempt_id, question_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
                """,
                (attempt_id, item["question_id"], item["selected_option"], 1 if item["is_correct"] else 0),
            )

        conn.commit()
        return {
            "attempt_id": attempt_id,
            "associate_id": payload.associate_id,
            "associate_name": assoc["name"],
            "account_id": payload.account_id,
            "account_name": account["name"],
            "pass_mark": account["pass_mark"],
            "passed": score_percentage >= account["pass_mark"],
            "score_percentage": score_percentage,
            "correct_answers": correct_count,
            "total_questions": total_questions,
            "created_at": now,
            "details": graded_details,
        }
    finally:
        conn.close()


@router.get("/history/{associate_id}")
def get_assessment_history(associate_id: int):
    """Get past assessment attempts for a given associate."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT aa.*, acc.name AS account_name, acc.pass_mark
            FROM assessment_attempts aa
            JOIN accounts acc ON aa.account_id = acc.id
            WHERE aa.associate_id = ?
            ORDER BY aa.id DESC
            """,
            (associate_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
