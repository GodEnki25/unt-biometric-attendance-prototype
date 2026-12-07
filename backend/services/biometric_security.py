"""Biometric-only process coordination, encryption, and semester state."""

import os
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from threading import RLock

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from backend.database import db


gate = RLock()
MAGIC = b"GF-AE1\x00"


class BiometricUnavailable(RuntimeError):
    pass


class DuplicateBiometric(ValueError):
    pass


def generation():
    value = os.getenv("GEOFACE_BIOMETRIC_GENERATION", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise BiometricUnavailable("Configure a biometric key generation.")
    return value


def secret_dir():
    value = os.getenv("GEOFACE_BIOMETRIC_SECRETS")
    if not value or not Path(value).is_absolute():
        raise BiometricUnavailable("Configure an absolute secret directory.")
    return Path(value)


def key_path():
    return secret_dir() / (generation() + ".aes")


def deadline():
    value = datetime.fromisoformat(os.environ["GEOFACE_BIOMETRIC_DEADLINE"])
    if value.utcoffset() is None:
        raise BiometricUnavailable("A deadline UTC offset is required.")
    return value


@contextmanager
def single_worker():
    """Hold an OS-backed SQLite lock for this database for the process lifetime."""
    with closing(sqlite3.connect(str(Path(db.DB_PATH).resolve()) + ".biometric-lock",
                                 timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            raise BiometricUnavailable("Another biometric worker owns this database.") from error
        yield


@contextmanager
def state_db():
    path = str(Path(db.DB_PATH).resolve()) + ".biometric-state"
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""CREATE TABLE IF NOT EXISTS purge (
            generation TEXT PRIMARY KEY, state TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS mfa (
            admin INTEGER PRIMARY KEY, window INTEGER NOT NULL,
            attempts INTEGER NOT NULL, accepted INTEGER NOT NULL
        )""")
        yield conn


def purge_state(conn):
    row = conn.execute("SELECT state FROM purge WHERE generation=?", (generation(),)).fetchone()
    return row[0] if row else "active"


def set_purge_state(conn, value):
    conn.execute("INSERT OR REPLACE INTO purge VALUES (?, ?)", (generation(), value))


def encryption_key():
    try:
        key = key_path().read_bytes()
    except OSError as error:
        raise BiometricUnavailable("Biometric key unavailable.") from error
    if len(key) != 32:
        raise BiometricUnavailable("Invalid biometric key.")
    return key


def active_key():
    with state_db() as conn:
        if purge_state(conn) != "active":
            raise BiometricUnavailable("Biometric enrollment period is closed.")
    return encryption_key()


def associated_data(user_id, template_type):
    return MAGIC + f"{generation()}:{int(user_id)}:{template_type}".encode("ascii")


def encrypt(value, key, user_id, template_type):
    nonce = os.urandom(12)
    return MAGIC + nonce + AESGCM(key).encrypt(
        nonce, value, associated_data(user_id, template_type)
    )


def decrypt(value, key, user_id, template_type):
    if not value.startswith(MAGIC):
        raise BiometricUnavailable("Biometric records require offline migration.")
    offset = len(MAGIC)
    return AESGCM(key).decrypt(
        value[offset:offset + 12], value[offset + 12:],
        associated_data(user_id, template_type)
    )