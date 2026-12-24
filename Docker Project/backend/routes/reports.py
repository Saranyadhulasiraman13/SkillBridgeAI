"""
API routes for Readiness Reports (Module 8) and Dashboard Statistics (Module 1).
"""

from datetime import datetime
from fastapi import APIRouter, HTTPException
from backend.ai_engine import analyze_skill_gaps, evaluate_readiness
from backend.database import get_connection

router = APIRouter(prefix="/api", tags=["Reports & Dashboard"])


def _compute_readiness_for_associate(conn, associate_id: int, save_to_db: bool = True) -> dict:
    """Compute (and optionally persist) the full readiness report for an associate."""
    assoc = conn.execute(
        """
        SELECT a.*, acc.name AS account_name, acc.description AS account_description, acc.pass_mark
        FROM associates a
        LEFT JOIN accounts acc ON a.account_id = acc.id
        WHERE a.id = ?
        """,
        (associate_id,),
    ).fetchone()

    if not assoc:
        raise HTTPException(status_code=404, detail="Associate not found.")

    if assoc["account_id"] is None:
        raise HTTPException(
            status_code=400,
            detail="Associate has not selected a client account yet.",
        )

    account_id = assoc["account_id"]
    reqs = conn.execute(
        "SELECT technology, required_level, is_mandatory FROM account_requirements WHERE account_id = ? ORDER BY id",
        (account_id,),
    ).fetchall()
    skills = conn.execute(
        "SELECT technology, proficiency_level FROM associate_skills WHERE associate_id = ?",
        (associate_id,),
    ).fetchall()

    skill_gap = analyze_skill_gaps([dict(r) for r in reqs], [dict(s) for s in skills])

    # Latest assessment attempt for this associate & account (fallback to latest overall if needed)
    attempt = conn.execute(
        """
        SELECT * FROM assessment_attempts
        WHERE associate_id = ? AND account_id = ?
        ORDER BY id DESC LIMIT 1
        """,
        (associate_id, account_id),
    ).fetchone()
    has_assessment = attempt is not None
    assessment_score = float(attempt["score_percentage"]) if attempt else 0.0

    # Latest evaluated mock interview for this associate & account
    interview = conn.execute(
        """
        SELECT * FROM mock_interviews
        WHERE associate_id = ? AND account_id = ? AND status = 'Evaluated'
        ORDER BY id DESC LIMIT 1
        """,
        (associate_id, account_id),
    ).fetchone()
    has_evaluated_interview = interview is not None
    interview_score = float(interview["score"]) if interview else 0.0
    trainer_feedback = interview["trainer_feedback"] if interview else "No evaluated mock interview yet."

    # Learning progress stats
    total_resources = conn.execute("SELECT COUNT(*) FROM learning_resources").fetchone()[0]
    completed_resources = conn.execute(
        "SELECT COUNT(*) FROM learning_progress WHERE associate_id = ? AND completed = 1",
        (associate_id,),
    ).fetchone()[0]

    # Recommended resources for weak topics
    weak_set = {t.lower() for t in skill_gap["weak_topics"]}
    all_res = conn.execute("SELECT id, technology FROM learning_resources").fetchall()
    recommended_ids = [r["id"] for r in all_res if r["technology"].strip().lower() in weak_set]
    completed_rec_count = 0
    if recommended_ids:
        placeholders = ",".join("?" for _ in recommended_ids)
        completed_rec_count = conn.execute(
            f"SELECT COUNT(*) FROM learning_progress WHERE associate_id = ? AND completed = 1 AND resource_id IN ({placeholders})",
            [associate_id, *recommended_ids],
        ).fetchone()[0]

    overall_score, status, explanation = evaluate_readiness(
        account_name=assoc["account_name"],
        pass_mark=float(assoc["pass_mark"]),
        assessment_score=assessment_score,
        interview_score=interview_score,
        has_assessment=has_assessment,
        has_evaluated_interview=has_evaluated_interview,
        skill_gap_result=skill_gap,
    )

    now = datetime.now().isoformat(timespec="seconds")
    if save_to_db:
        # Keep the latest report up to date in readiness_reports
        existing = conn.execute(
            "SELECT id FROM readiness_reports WHERE associate_id = ? AND account_id = ?",
            (associate_id, account_id),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE readiness_reports
                SET assessment_score = ?, interview_score = ?, overall_score = ?, status = ?, explanation = ?, generated_at = ?
                WHERE id = ?
                """,
                (assessment_score, interview_score, overall_score, status, explanation, now, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO readiness_reports
                (associate_id, account_id, assessment_score, interview_score, overall_score, status, explanation, generated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (associate_id, account_id, assessment_score, interview_score, overall_score, status, explanation, now),
            )
        conn.commit()

    return {
        "associate": {
            "id": assoc["id"],
            "name": assoc["name"],
            "email": assoc["email"],
        },
        "account": {
            "id": account_id,
            "name": assoc["account_name"],
            "description": assoc["account_description"],
            "pass_mark": float(assoc["pass_mark"]),
        },
        "skill_gap": skill_gap,
        "assessment": {
            "attempted": has_assessment,
            "score": assessment_score,
            "correct_answers": attempt["correct_answers"] if attempt else 0,
            "total_questions": attempt["total_questions"] if attempt else 0,
            "taken_at": attempt["created_at"] if attempt else None,
        },
        "mock_interview": {
            "evaluated": has_evaluated_interview,
            "score": interview_score,
            "trainer_feedback": trainer_feedback,
            "evaluated_at": interview["evaluated_at"] if interview else None,
        },
        "learning_progress": {
            "total_resources": total_resources,
            "completed_resources": completed_resources,
            "recommended_total": len(recommended_ids),
            "recommended_completed": completed_rec_count,
        },
        "overall_score": overall_score,
        "status": status,
        "explanation": explanation,
        "generated_at": now,
    }


@router.get("/reports/readiness/{associate_id}")
def get_readiness_report(associate_id: int):
    """Generate and return the live readiness report for an associate."""
    conn = get_connection()
    try:
        return _compute_readiness_for_associate(conn, associate_id, save_to_db=True)
    finally:
        conn.close()


@router.get("/dashboard/stats")
def get_dashboard_stats():
    """Return KPI counts, chart datasets, and recent assessment activity for Module 1 Dashboard."""
    conn = get_connection()
    try:
        total_accounts = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        total_associates = conn.execute("SELECT COUNT(*) FROM associates").fetchone()[0]
        assessments_completed = conn.execute("SELECT COUNT(*) FROM assessment_attempts").fetchone()[0]

        associates = conn.execute("SELECT id, name, account_id FROM associates").fetchall()
        ready_count = 0
        needs_improvement_count = 0
        associate_performance = []

        for assoc in associates:
            if assoc["account_id"] is None:
                needs_improvement_count += 1
                associate_performance.append(
                    {
                        "name": assoc["name"],
                        "assessment_score": 0.0,
                        "interview_score": 0.0,
                        "overall_score": 0.0,
                        "status": "NEEDS IMPROVEMENT",
                    }
                )
                continue

            report = _compute_readiness_for_associate(conn, assoc["id"], save_to_db=True)
            if report["status"] == "READY":
                ready_count += 1
            else:
                needs_improvement_count += 1

            associate_performance.append(
                {
                    "name": assoc["name"],
                    "assessment_score": report["assessment"]["score"],
                    "interview_score": report["mock_interview"]["score"],
                    "overall_score": report["overall_score"],
                    "status": report["status"],
                }
            )

        recent_attempts = conn.execute(
            """
            SELECT aa.id, a.name AS associate_name, acc.name AS account_name,
                   aa.score_percentage, aa.correct_answers, aa.total_questions,
                   acc.pass_mark, aa.created_at
            FROM assessment_attempts aa
            JOIN associates a ON aa.associate_id = a.id
            JOIN accounts acc ON aa.account_id = acc.id
            ORDER BY aa.id DESC
            LIMIT 8
            """
        ).fetchall()

        return {
            "kpis": {
                "total_accounts": total_accounts,
                "total_associates": total_associates,
                "assessments_completed": assessments_completed,
                "ready_associates": ready_count,
                "needs_improvement": needs_improvement_count,
            },
            "readiness_breakdown": {
                "ready": ready_count,
                "needs_improvement": needs_improvement_count,
            },
            "associate_performance": associate_performance,
            "recent_activities": [dict(r) for r in recent_attempts],
        }
    finally:
        conn.close()
