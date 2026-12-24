"""
API routes for Skill Gap Analysis (Module 4) and Quick Learning Resources (Module 5).
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from backend.ai_engine import analyze_skill_gaps
from backend.database import get_connection
from backend.models import LearningProgressToggle

router = APIRouter(prefix="/api", tags=["Skill Gap & Learning"])


@router.get("/skill-gap/{associate_id}")
def get_skill_gap(associate_id: int, account_id: Optional[int] = Query(default=None)):
    """
    Compare an associate's skills against their assigned (or specified) client account requirements.
    """
    conn = get_connection()
    try:
        assoc = conn.execute("SELECT * FROM associates WHERE id = ?", (associate_id,)).fetchone()
        if not assoc:
            raise HTTPException(status_code=404, detail="Associate not found.")

        target_account_id = account_id if account_id is not None else assoc["account_id"]
        if target_account_id is None:
            raise HTTPException(
                status_code=400,
                detail="Associate has no client account selected. Please select an account in Associate Profile.",
            )

        account = conn.execute("SELECT * FROM accounts WHERE id = ?", (target_account_id,)).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Client account not found.")

        reqs = conn.execute(
            "SELECT technology, required_level, is_mandatory FROM account_requirements WHERE account_id = ? ORDER BY id",
            (target_account_id,),
        ).fetchall()

        skills = conn.execute(
            "SELECT technology, proficiency_level FROM associate_skills WHERE associate_id = ?",
            (associate_id,),
        ).fetchall()

        analysis = analyze_skill_gaps(
            [dict(r) for r in reqs],
            [dict(s) for s in skills],
        )

        return {
            "associate_id": assoc["id"],
            "associate_name": assoc["name"],
            "account_id": account["id"],
            "account_name": account["name"],
            **analysis,
        }
    finally:
        conn.close()


@router.get("/learning/resources")
def get_learning_resources(associate_id: Optional[int] = Query(default=None)):
    """
    Return all learning resources.
    If associate_id is provided, also include:
      - whether each resource is marked completed by the associate
      - whether the resource matches one of the associate's weak/missing topics (recommended)
    """
    conn = get_connection()
    try:
        resources = conn.execute("SELECT * FROM learning_resources ORDER BY technology, id").fetchall()
        completed_ids = set()
        weak_techs_lower = set()

        if associate_id is not None:
            assoc = conn.execute("SELECT * FROM associates WHERE id = ?", (associate_id,)).fetchone()
            if not assoc:
                raise HTTPException(status_code=404, detail="Associate not found.")

            prog_rows = conn.execute(
                "SELECT resource_id FROM learning_progress WHERE associate_id = ? AND completed = 1",
                (associate_id,),
            ).fetchall()
            completed_ids = {r["resource_id"] for r in prog_rows}

            if assoc["account_id"] is not None:
                reqs = conn.execute(
                    "SELECT technology, required_level, is_mandatory FROM account_requirements WHERE account_id = ?",
                    (assoc["account_id"],),
                ).fetchall()
                skills = conn.execute(
                    "SELECT technology, proficiency_level FROM associate_skills WHERE associate_id = ?",
                    (associate_id,),
                ).fetchall()
                gap = analyze_skill_gaps([dict(r) for r in reqs], [dict(s) for s in skills])
                weak_techs_lower = {t.strip().lower() for t in gap["weak_topics"]}

        result = []
        for res in resources:
            item = dict(res)
            item["completed"] = res["id"] in completed_ids
            item["recommended"] = res["technology"].strip().lower() in weak_techs_lower
            result.append(item)

        # Sort recommended resources first so associates see weak-topic notes at the top
        result.sort(key=lambda x: (not x["recommended"], x["technology"], x["id"]))
        return result
    finally:
        conn.close()


@router.post("/learning/progress")
def toggle_learning_progress(payload: LearningProgressToggle):
    """Mark a learning resource as completed or incomplete for an associate."""
    conn = get_connection()
    try:
        assoc = conn.execute("SELECT id FROM associates WHERE id = ?", (payload.associate_id,)).fetchone()
        if not assoc:
            raise HTTPException(status_code=404, detail="Associate not found.")
        res = conn.execute("SELECT id FROM learning_resources WHERE id = ?", (payload.resource_id,)).fetchone()
        if not res:
            raise HTTPException(status_code=404, detail="Learning resource not found.")

        now = datetime.now().isoformat(timespec="seconds") if payload.completed else None
        conn.execute(
            """
            INSERT INTO learning_progress (associate_id, resource_id, completed, completed_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(associate_id, resource_id) DO UPDATE SET
                completed = excluded.completed,
                completed_at = excluded.completed_at
            """,
            (payload.associate_id, payload.resource_id, 1 if payload.completed else 0, now),
        )
        conn.commit()
        return {
            "associate_id": payload.associate_id,
            "resource_id": payload.resource_id,
            "completed": payload.completed,
            "completed_at": now,
        }
    finally:
        conn.close()
