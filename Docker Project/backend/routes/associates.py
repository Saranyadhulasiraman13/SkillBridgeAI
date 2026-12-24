"""
API routes for Associate Profile Management (Module 3).
Allows associates to register, select a client account, manage skills, and update profiles.
"""

from datetime import datetime
import sqlite3
from fastapi import APIRouter, HTTPException, status
from backend.database import get_connection
from backend.models import AssociateCreate, AssociateUpdate

router = APIRouter(prefix="/api/associates", tags=["Associates"])


def _fetch_associate_detail(conn: sqlite3.Connection, associate_id: int) -> dict:
    row = conn.execute(
        """
        SELECT a.*, acc.name AS account_name, acc.pass_mark AS account_pass_mark
        FROM associates a
        LEFT JOIN accounts acc ON a.account_id = acc.id
        WHERE a.id = ?
        """,
        (associate_id,),
    ).fetchone()
    if not row:
        return None

    skills = conn.execute(
        "SELECT id, technology, proficiency_level FROM associate_skills WHERE associate_id = ? ORDER BY id",
        (associate_id,),
    ).fetchall()

    associate = dict(row)
    associate["skills"] = [dict(s) for s in skills]
    return associate


@router.get("")
def list_associates():
    """List all registered associates with their assigned account and skills."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT id FROM associates ORDER BY id DESC").fetchall()
        return [_fetch_associate_detail(conn, r["id"]) for r in rows]
    finally:
        conn.close()


@router.get("/{associate_id}")
def get_associate(associate_id: int):
    """Get a single associate's full profile."""
    conn = get_connection()
    try:
        assoc = _fetch_associate_detail(conn, associate_id)
        if not assoc:
            raise HTTPException(status_code=404, detail="Associate not found.")
        return assoc
    finally:
        conn.close()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_associate(payload: AssociateCreate):
    """Register a new associate with optional client account and technical skills."""
    conn = get_connection()
    try:
        if payload.account_id is not None:
            acc = conn.execute("SELECT id FROM accounts WHERE id = ?", (payload.account_id,)).fetchone()
            if not acc:
                raise HTTPException(status_code=400, detail="Selected client account does not exist.")

        now = datetime.now().isoformat(timespec="seconds")
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO associates (name, email, account_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (payload.name.strip(), payload.email.strip().lower(), payload.account_id, now, now),
        )
        associate_id = cursor.lastrowid

        for skill in payload.skills:
            cursor.execute(
                "INSERT INTO associate_skills (associate_id, technology, proficiency_level) VALUES (?, ?, ?)",
                (associate_id, skill.technology.strip(), skill.proficiency_level),
            )

        conn.commit()
        return _fetch_associate_detail(conn, associate_id)
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="An associate with this email is already registered.")
    finally:
        conn.close()


@router.put("/{associate_id}")
def update_associate(associate_id: int, payload: AssociateUpdate):
    """Update an associate's profile, selected client account, and skills."""
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM associates WHERE id = ?", (associate_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Associate not found.")

        if payload.account_id is not None:
            acc = conn.execute("SELECT id FROM accounts WHERE id = ?", (payload.account_id,)).fetchone()
            if not acc:
                raise HTTPException(status_code=400, detail="Selected client account does not exist.")

        now = datetime.now().isoformat(timespec="seconds")
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE associates SET name = ?, email = ?, account_id = ?, updated_at = ? WHERE id = ?",
            (payload.name.strip(), payload.email.strip().lower(), payload.account_id, now, associate_id),
        )

        # Replace skills cleanly
        cursor.execute("DELETE FROM associate_skills WHERE associate_id = ?", (associate_id,))
        for skill in payload.skills:
            cursor.execute(
                "INSERT INTO associate_skills (associate_id, technology, proficiency_level) VALUES (?, ?, ?)",
                (associate_id, skill.technology.strip(), skill.proficiency_level),
            )

        conn.commit()
        return _fetch_associate_detail(conn, associate_id)
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Another associate already uses this email.")
    finally:
        conn.close()


@router.delete("/{associate_id}")
def delete_associate(associate_id: int):
    """Delete an associate profile."""
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM associates WHERE id = ?", (associate_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Associate not found.")
        conn.execute("DELETE FROM associates WHERE id = ?", (associate_id,))
        conn.commit()
        return {"message": "Associate deleted successfully.", "id": associate_id}
    finally:
        conn.close()
