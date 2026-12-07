"""Root administrator biometric lifecycle endpoints."""

import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from hmac import compare_digest
from typing import Literal

import pyotp
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, SecretStr

from backend.database.biometric_db import clear_index, has_periocular_columns, unpack_face
from backend.database.db import get_db_connection
from backend.routes.admin import log_action
from backend.services.biometric_security import (
    BiometricUnavailable, deadline, decrypt, encryption_key, gate, generation, key_path, purge_state,
    secret_dir, set_purge_state, state_db,
)
from backend.services.token_service import require_root_admin
from biometrics.backend.api import clear_biometric_runtime


router = APIRouter(prefix="/admin/biometrics", tags=["Biometrics"])
AUDIT_ACTION = "student_biometrics_deleted"


class DeleteRequest(BaseModel):
    confirm: Literal["DELETE STUDENT BIOMETRICS"]
    code: SecretStr


def configured_deadline():
    try:
        return deadline()
    except (KeyError, ValueError) as error:
        raise BiometricUnavailable("Configure the biometric deadline.") from error


def verify_generation(conn):
    separate = has_periocular_columns(conn)
    columns = "*" if separate else "*, NULL AS periocular_dim, NULL AS periocular_embedding"
    rows = conn.execute(f"SELECT {columns} FROM face_profiles WHERE embedding_path IS NOT NULL")
    first = rows.fetchone()
    if first is None:
        return
    key = encryption_key()
    from itertools import chain
    for row in chain((first,), rows):
        _, bundled_eyes, dimension = unpack_face(
            row["embedding_path"], key, row["user_id"], row["periocular_dim"]
        )
        if row["periocular_embedding"] is not None:
            if bundled_eyes is not None or dimension is None:
                raise BiometricUnavailable("Invalid periocular profile.")
            decrypt(row["periocular_embedding"], key, row["user_id"], f"peri:{dimension}")


def verify_mfa(conn, admin_id, code, now):
    step = now // 30
    with closing(conn.cursor()) as cursor:
        row = cursor.execute("SELECT window, attempts, accepted FROM mfa WHERE admin=?",
                             (admin_id,)).fetchone()
    window, attempts, accepted = row or (step // 10, 0, -1)
    if step // 10 > window:
        window, attempts = step // 10, 0
    if attempts >= 5:
        return 429
    try:
        secret = (secret_dir() / f"admin-{admin_id}.totp").read_text(encoding="ascii").strip()
        expected = pyotp.TOTP(secret).generate_otp(step)
    except (OSError, ValueError) as error:
        raise BiometricUnavailable("Administrator MFA unavailable.") from error
    valid = (len(code) == 6 and code.isascii() and code.isdigit()
             and step > accepted and compare_digest(code, expected))
    conn.execute("INSERT OR REPLACE INTO mfa VALUES (?, ?, ?, ?)",
                 (admin_id, window, attempts + int(not valid), step if valid else accepted))
    return 200 if valid else 403


@router.get("")
def biometric_status(admin=Depends(require_root_admin)):
    limit = configured_deadline()
    with gate, state_db() as state, closing(get_db_connection()) as conn:
        count = conn.execute("""SELECT COUNT(*) FROM face_profiles fp
            JOIN users u ON u.user_id=fp.user_id
            WHERE u.role='student' AND fp.embedding_path IS NOT NULL""").fetchone()[0]
        return {"count": count, "deadline": limit.isoformat(),
                "due": datetime.now(timezone.utc) >= limit, "state": purge_state(state)}


@router.post("/delete")
def delete_biometrics(body: DeleteRequest, admin=Depends(require_root_admin)):
    admin_id = admin["user_id"]
    with gate:
        if datetime.now(timezone.utc) < configured_deadline():
            raise HTTPException(409, "Biometric deletion is not due.")
        with state_db() as state:
            if purge_state(state) == "done":
                return {"state": "done"}
            result = verify_mfa(state, admin_id, body.code.get_secret_value(), int(time.time()))
        # Failed attempts must commit to the sidecar before returning an error.
        if result != 200:
            raise HTTPException(result, "Authenticator verification failed.")
        try:
            with closing(get_db_connection()) as conn:
                conn.execute("PRAGMA secure_delete=ON")
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    remaining = conn.execute("""SELECT 1 FROM face_profiles p
                        LEFT JOIN users u ON u.user_id=p.user_id
                        WHERE u.role IS NULL OR u.role != 'student' LIMIT 1""").fetchone()
                    if remaining:
                        raise HTTPException(409, "Non-student biometric records need separate review.")
                    verify_generation(conn)
                    with state_db() as state:
                        set_purge_state(state, "pending")
                    clear_biometric_runtime()
                    clear_index()
                    conn.execute("""DELETE FROM face_profiles
                        WHERE user_id IN (SELECT user_id FROM users WHERE role='student')""")
                    details = {"generation": generation()}
                    if not conn.execute("""SELECT 1 FROM admin_audit_logs
                            WHERE action=? AND details=?""",
                            (AUDIT_ACTION, json.dumps(details))).fetchone():
                        log_action(conn, admin_id, AUDIT_ACTION, details=details)
            key_path().unlink(missing_ok=True)
            with state_db() as state:
                set_purge_state(state, "done")
        except (OSError, sqlite3.Error) as error:
            raise BiometricUnavailable("Biometric deletion requires recovery.") from error
        return {"state": "done"}