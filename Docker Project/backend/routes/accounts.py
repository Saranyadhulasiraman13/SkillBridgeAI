"""
API routes for Client Account Configuration (Module 2).
Supports creating, viewing, updating, and deleting client accounts and their technology requirements.
"""

from datetime import datetime
import sqlite3
from fastapi import APIRouter, HTTPException, status
from backend.database import get_connection
from backend.models import AccountCreate, AccountUpdate

router = APIRouter(prefix="/api/accounts", tags=["Accounts"])


def _fetch_account_with_requirements(conn: sqlite3.Connection, account_id: int) -> dict:
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if not row:
        return None
    reqs = conn.execute(
        "SELECT id, technology, required_level, is_mandatory FROM account_requirements WHERE account_id = ? ORDER BY id",
        (account_id,),
    ).fetchall()
    account = dict(row)
    account["requirements"] = [
        {
            "id": r["id"],
            "technology": r["technology"],
            "required_level": r["required_level"],
            "is_mandatory": bool(r["is_mandatory"]),
        }
        for r in reqs
    ]
    return account


@router.get("")
def list_accounts():
    """List all client accounts along with their required technologies."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT id FROM accounts ORDER BY id DESC").fetchall()
        return [_fetch_account_with_requirements(conn, r["id"]) for r in rows]
    finally:
        conn.close()


@router.get("/{account_id}")
def get_account(account_id: int):
    """Get a single client account by ID."""
    conn = get_connection()
    try:
        account = _fetch_account_with_requirements(conn, account_id)
        if not account:
            raise HTTPException(status_code=404, detail="Client account not found.")
        return account
    finally:
        conn.close()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate):
    """Create a new client account with technology requirements and pass mark."""
    conn = get_connection()
    try:
        now = datetime.now().isoformat(timespec="seconds")
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO accounts (name, description, pass_mark, created_at) VALUES (?, ?, ?, ?)",
            (payload.name.strip(), payload.description.strip(), payload.pass_mark, now),
        )
        account_id = cursor.lastrowid

        for req in payload.requirements:
            cursor.execute(
                "INSERT INTO account_requirements (account_id, technology, required_level, is_mandatory) VALUES (?, ?, ?, ?)",
                (account_id, req.technology.strip(), req.required_level, 1 if req.is_mandatory else 0),
            )

        conn.commit()
        return _fetch_account_with_requirements(conn, account_id)
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="An account with this name already exists.")
    finally:
        conn.close()


@router.put("/{account_id}")
def update_account(account_id: int, payload: AccountUpdate):
    """Update an existing client account and replace its technology requirements."""
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Client account not found.")

        cursor = conn.cursor()
        cursor.execute(
            "UPDATE accounts SET name = ?, description = ?, pass_mark = ? WHERE id = ?",
            (payload.name.strip(), payload.description.strip(), payload.pass_mark, account_id),
        )

        # Replace requirements cleanly
        cursor.execute("DELETE FROM account_requirements WHERE account_id = ?", (account_id,))
        for req in payload.requirements:
            cursor.execute(
                "INSERT INTO account_requirements (account_id, technology, required_level, is_mandatory) VALUES (?, ?, ?, ?)",
                (account_id, req.technology.strip(), req.required_level, 1 if req.is_mandatory else 0),
            )

        conn.commit()
        return _fetch_account_with_requirements(conn, account_id)
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Another account with this name already exists.")
    finally:
        conn.close()


@router.delete("/{account_id}")
def delete_account(account_id: int):
    """Delete a client account by ID."""
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Client account not found.")
        conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
        conn.commit()
        return {"message": "Account deleted successfully.", "id": account_id}
    finally:
        conn.close()
