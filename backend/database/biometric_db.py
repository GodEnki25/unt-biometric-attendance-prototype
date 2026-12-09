import os
import sqlite3
import struct
from contextlib import closing

import numpy as np

from backend.database import db
from backend.services.biometric_index import EMBEDDING_DIM, ExactIndex
from backend.services.biometric_security import (
    BiometricUnavailable, DuplicateBiometric, active_key, decrypt, encrypt, gate,
)

from backend.database.db import get_db_connection


MAX_TEMPLATES = 3
MIN_NORM = 1e-8


def prepare_face_embeddings(embedding):

    embeddings = np.asarray(
        embedding,
        dtype=np.float32
    )

    if embeddings.ndim == 1:

        if embeddings.shape[0] != EMBEDDING_DIM:
            raise ValueError(
                "Face embedding must contain 512 values."
            )

        embeddings = embeddings.reshape(
            1,
            EMBEDDING_DIM
        )

    elif embeddings.ndim == 2:

        if (
            embeddings.shape[1] != EMBEDDING_DIM
            or embeddings.shape[0] not in (1, MAX_TEMPLATES)
        ):
            raise ValueError(
                "Expected 1 or 3 face embeddings of 512 values."
            )

    else:

        raise ValueError(
            "Invalid face embedding dimensions."
        )

    if not np.isfinite(embeddings).all():
        raise ValueError(
            "Face embeddings contain invalid values."
        )

    norms = np.linalg.norm(
        embeddings,
        axis=1
    )

    if np.any(norms <= MIN_NORM):
        raise ValueError(
            "Face embeddings have invalid norms."
        )

    embeddings = embeddings / norms[:, None]

    return np.ascontiguousarray(
        embeddings,
        dtype=np.float32
    )


def prepare_periocular_embeddings(embedding):

    embeddings = np.asarray(
        embedding,
        dtype=np.float32
    )

    if embeddings.ndim != 2:
        raise ValueError(
            "Periocular embeddings must be a 2D array."
        )

    if embeddings.shape[0] != MAX_TEMPLATES:
        raise ValueError(
            "Expected exactly 3 periocular embeddings."
        )

    if embeddings.shape[1] == 0:
        raise ValueError(
            "Invalid periocular embedding dimension."
        )

    if not np.isfinite(embeddings).all():
        raise ValueError(
            "Periocular embeddings contain invalid values."
        )

    norms = np.linalg.norm(
        embeddings,
        axis=1
    )

    if np.any(norms <= MIN_NORM):
        raise ValueError(
            "Periocular embeddings have invalid norms."
        )

    embeddings = embeddings / norms[:, None]

    return np.ascontiguousarray(
        embeddings,
        dtype=np.float32
    )


def has_periocular_columns(conn):
    names = {row[1] for row in conn.execute("PRAGMA table_info(face_profiles)")}
    if ("periocular_embedding" in names) != ("periocular_dim" in names):
        raise BiometricUnavailable("Incomplete periocular schema.")
    return "periocular_embedding" in names


def decode_face(blob):
    values = np.frombuffer(blob, dtype=np.float32)
    if values.size == EMBEDDING_DIM:
        return prepare_face_embeddings(values)[0]
    return prepare_face_embeddings(values.reshape(MAX_TEMPLATES, EMBEDDING_DIM))


def decode_eyes(blob, dimension):
    values = np.frombuffer(blob, dtype=np.float32)
    return prepare_periocular_embeddings(values.reshape(MAX_TEMPLATES, dimension))


_writer = None
_index = None
_version = None


def clear_index():
    global _index, _version
    if _index is not None:
        _index.clear()
    _index = None
    _version = None


def close_index():
    global _writer
    with gate:
        clear_index()
        if _writer is not None:
            _writer.close()
            _writer = None


def writer():
    global _writer
    if _writer is None:
        _writer = sqlite3.connect(db.DB_PATH, check_same_thread=False)
        _writer.row_factory = sqlite3.Row
        _writer.execute("PRAGMA foreign_keys=ON")
    return _writer


def current_index(conn, key):
    global _index, _version
    version = conn.execute("PRAGMA data_version").fetchone()[0]
    if _index is None or version != _version:
        clear_index()
        candidate = ExactIndex()
        columns = "*, NULL AS periocular_dim" if not has_periocular_columns(conn) else "*"
        for row in conn.execute(f"SELECT {columns} FROM face_profiles WHERE embedding_path IS NOT NULL"):
            face, _, _ = unpack_face(row["embedding_path"], key, row["user_id"], row["periocular_dim"])
            candidate.add(decode_face(face))
        _index = candidate
        _version = version
    return _index


def threshold():
    value = float(os.environ.get("GEOFACE_DUPLICATE_THRESHOLD", "0.70"))
    if not 0 < value <= 1:
        raise BiometricUnavailable("Invalid duplicate threshold.")
    return value


def _save(user_id, faces, eyes=None):
    with gate:
        key = active_key()
        conn = writer()
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                user = conn.execute("SELECT role FROM users WHERE user_id=?", (user_id,)).fetchone()
                if user is None or user["role"] != "student":
                    raise BiometricUnavailable("Student enrollment is required.")
                if conn.execute("SELECT 1 FROM face_profiles WHERE user_id=?", (user_id,)).fetchone():
                    raise DuplicateBiometric("A biometric enrollment already exists.")
                index = current_index(conn, key)
                if index.matches(faces, threshold()):
                    raise DuplicateBiometric("A biometric enrollment already exists.")
                if eyes is None:
                    face_blob = encrypt(faces.tobytes(), key, user_id, "face")
                    conn.execute("INSERT INTO face_profiles(user_id, embedding_path) VALUES (?,?)",
                                 (user_id, face_blob))
                elif has_periocular_columns(conn):
                    dimension = eyes.shape[1]
                    face_blob = encrypt(faces.tobytes(), key, user_id, f"face:{dimension}")
                    eye_blob = encrypt(eyes.tobytes(), key, user_id, f"peri:{dimension}")
                    conn.execute("""INSERT INTO face_profiles
                        (user_id, embedding_path, periocular_embedding, periocular_dim)
                        VALUES (?, ?, ?, ?)""", (user_id, face_blob, eye_blob, dimension))
                else:
                    # Existing installations can have only the original BLOB column.
                    # Store an authenticated periocular envelope in the same column.
                    payload = struct.pack(">I", eyes.shape[1]) + faces.tobytes() + eyes.tobytes()
                    bundle = b"GF-B1" + encrypt(payload, key, user_id, "bundle")
                    conn.execute("INSERT INTO face_profiles(user_id, embedding_path) VALUES (?,?)",
                                 (user_id, bundle))
            index.add(faces)
        except BaseException:
            clear_index()
            raise


def save_face_embedding(user_id, embedding):
    _save(user_id, prepare_face_embeddings(embedding))


def save_biometric_templates(user_id, face_embeddings, periocular_embeddings):
    faces = prepare_face_embeddings(face_embeddings)
    if len(faces) != MAX_TEMPLATES:
        raise ValueError("Expected three full-face embeddings.")
    _save(user_id, faces, prepare_periocular_embeddings(periocular_embeddings))


def unpack_face(blob, key, user_id, dimension):
    if not blob.startswith(b"GF-B1"):
        kind = "face" if dimension is None else f"face:{dimension}"
        return decrypt(blob, key, user_id, kind), None, dimension
    if dimension is not None:
        raise BiometricUnavailable("Unexpected bundle metadata.")
    payload = decrypt(blob[5:], key, user_id, "bundle")
    dimension = struct.unpack(">I", payload[:4])[0]
    end = 4 + MAX_TEMPLATES * EMBEDDING_DIM * 4
    return payload[4:end], payload[end:], dimension


def get_biometric_templates(user_id):
    with gate, closing(get_db_connection()) as conn:
        separate = has_periocular_columns(conn)
        columns = "embedding_path, periocular_embedding, periocular_dim" if separate else "embedding_path"
        row = conn.execute(f"SELECT {columns} FROM face_profiles WHERE user_id=?",
                           (user_id,)).fetchone()
        if row is None or row["embedding_path"] is None:
            return {"face": None, "periocular": None}
        key = active_key()
        stored_dimension = row["periocular_dim"] if separate else None
        face_blob, eye_blob, dimension = unpack_face(row["embedding_path"], key, user_id, stored_dimension)
        if separate and not row["embedding_path"].startswith(b"GF-B1"):
            encrypted_eyes = row["periocular_embedding"]
            if encrypted_eyes is not None:
                eye_blob = decrypt(encrypted_eyes, key, user_id, f"peri:{dimension}")
        if (eye_blob is None) != (dimension is None):
            raise BiometricUnavailable("Invalid periocular metadata.")
        return {
            "face": decode_face(face_blob),
            "periocular": decode_eyes(eye_blob, dimension)
            if eye_blob is not None else None,
        }


def get_face_embedding(user_id):
    return get_biometric_templates(user_id)["face"]


def get_periocular_embedding(user_id):
    return get_biometric_templates(user_id)["periocular"]