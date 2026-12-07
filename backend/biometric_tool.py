"""Offline biometric key provisioning and explicit legacy migration."""

import argparse
import os
from contextlib import closing
from pathlib import Path

import pyotp

from backend.database import db
from backend.database.biometric_db import decode_eyes, decode_face, has_periocular_columns
from backend.services.biometric_security import (
    MAGIC, active_key, decrypt, encrypt, generation, key_path, purge_state,
    secret_dir, single_worker, state_db,
)


def new_secret(path, value):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:
        file.write(value)
        file.flush()
        os.fsync(file.fileno())


def convert(blob, kind, key, user, validate):
    if blob.startswith(MAGIC):
        validate(decrypt(blob, key, user, kind))
        return blob
    validate(blob)
    encrypted = encrypt(blob, key, user, kind)
    if decrypt(encrypted, key, user, kind) != blob:
        raise RuntimeError("Migration verification failed.")
    return encrypted


def migrate(path):
    if not path.resolve(strict=True).is_file():
        raise ValueError("An existing SQLite database is required.")
    db.DB_PATH = str(path.resolve())
    count = 0
    with single_worker(), closing(db.get_db_connection()) as conn:
        key = active_key()
        conn.execute("PRAGMA secure_delete=ON")
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            separate = has_periocular_columns(conn)
            columns = ", p.periocular_embedding, p.periocular_dim" if separate else ""
            rows = conn.execute(f"""SELECT p.user_id, p.embedding_path, u.role {columns}
                FROM face_profiles p LEFT JOIN users u ON u.user_id=p.user_id""")
            for row in rows:
                user, face = row["user_id"], row["embedding_path"]
                if row["role"] != "student":
                    raise ValueError("Non-student profiles require separate review.")
                if face is None:
                    raise ValueError("Incomplete biometric profile requires review.")
                dimension = row["periocular_dim"] if separate else None
                eyes = row["periocular_embedding"] if separate else None
                if (eyes is None) != (dimension is None):
                    raise ValueError("Incomplete periocular profile.")
                if face.startswith(b"GF-B1"):
                    from backend.database.biometric_db import unpack_face
                    face_data, eye_data, eye_dim = unpack_face(face, key, user, dimension)
                    decode_face(face_data)
                    decode_eyes(eye_data, eye_dim)
                    continue
                kind = "face" if dimension is None else f"face:{dimension}"
                encrypted_face = convert(face, kind, key, user, decode_face)
                if eyes is not None:
                    encrypted_eyes = convert(eyes, f"peri:{dimension}", key, user,
                                             lambda data: decode_eyes(data, dimension))
                    conn.execute("""UPDATE face_profiles SET embedding_path=?, periocular_embedding=?
                                    WHERE user_id=?""", (encrypted_face, encrypted_eyes, user))
                else:
                    conn.execute("UPDATE face_profiles SET embedding_path=? WHERE user_id=?",
                                 (encrypted_face, user))
                count += int(not face.startswith(MAGIC) or
                             (eyes is not None and not eyes.startswith(MAGIC)))
        checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        print(f"Converted {count} profiles. WAL checkpoint status: {tuple(checkpoint)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("provision-key")
    sub.add_parser("migrate").add_argument("--confirm", action="store_true", required=True)
    sub.add_parser("provision-mfa").add_argument("admin_id", type=int)
    args = parser.parse_args()
    db.DB_PATH = str(args.database.resolve(strict=True))
    if args.command == "migrate":
        migrate(args.database)
        return
    with single_worker():
        if args.command == "provision-key":
            with state_db() as conn:
                if purge_state(conn) != "active":
                    raise RuntimeError("Choose a new generation identifier.")
                new_secret(key_path(), os.urandom(32))
            print(f"Provisioned biometric generation {generation()}.")
        else:
            with closing(db.get_db_connection()) as conn:
                root = conn.execute("""SELECT 1 FROM users WHERE user_id=?
                    AND role='admin' AND is_root_admin=1""", (args.admin_id,)).fetchone()
            if root is None:
                raise ValueError("The selected account is not the root administrator.")
            secret = pyotp.random_base32()
            new_secret(secret_dir() / f"admin-{args.admin_id}.totp", secret.encode("ascii"))
            print("Read the setup key privately from the generated .totp file and add it as "
                  "a time-based key in the authenticator.")


if __name__ == "__main__":
    main()