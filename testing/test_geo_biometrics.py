"""Run against synthetic data with python -m unittest tests.test_geo_biometrics."""

import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import numpy as np
from cryptography.exceptions import InvalidTag

from backend.biometric_tool import migrate
from backend.database import biometric_db, db
from backend.services import biometric_security as security


class BiometricTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.database = self.root / "synthetic.db"
        overrides = patch.dict(os.environ, {
            "GEOFACE_BIOMETRIC_SECRETS": str(self.root),
            "GEOFACE_BIOMETRIC_GENERATION": "synthetic",
            "GEOFACE_DUPLICATE_THRESHOLD": "0.9",
        })
        overrides.start()
        self.addCleanup(overrides.stop)
        path = patch.object(db, "DB_PATH", str(self.database))
        path.start()
        self.addCleanup(path.stop)
        self.addCleanup(biometric_db.close_index)
        self.key = os.urandom(32)
        security.key_path().write_bytes(self.key)
        with closing(sqlite3.connect(self.database)) as conn, conn:
            conn.executescript("""
                CREATE TABLE users(user_id INTEGER PRIMARY KEY, role TEXT);
                INSERT INTO users VALUES (1,'student'),(2,'student'),(3,'student');
                CREATE TABLE face_profiles(
                    face_profile_id INTEGER PRIMARY KEY, user_id INTEGER UNIQUE,
                    embedding_path BLOB, FOREIGN KEY (user_id) REFERENCES users(user_id)
                );
                CREATE TABLE attendance_records(id INTEGER PRIMARY KEY);
                INSERT INTO attendance_records VALUES(1);
            """)
        self.faces = np.eye(512, dtype=np.float32)[:3]
        self.eyes = np.eye(8, dtype=np.float32)[:3]

    def test_envelope(self):
        seal = lambda: security.encrypt(b"synthetic", self.key, 1, "face")
        encrypted = seal()
        self.assertEqual(security.decrypt(encrypted, self.key, 1, "face"), b"synthetic")
        offset = len(security.MAGIC)
        self.assertEqual(len({seal()[offset:offset + 12] for _ in range(1000)}), 1000)
        for value, key, uid, kind in (
            (encrypted[:-1] + bytes([encrypted[-1] ^ 1]), self.key, 1, "face"),
            (encrypted, os.urandom(32), 1, "face"),
            (encrypted, self.key, 2, "face"),
            (encrypted, self.key, 1, "peri"),
        ):
            with self.assertRaises(InvalidTag):
                security.decrypt(value, key, uid, kind)

    def test_bundle_and_duplicate_and_restart(self):
        biometric_db.save_biometric_templates(1, self.faces, self.eyes)
        result = biometric_db.get_biometric_templates(1)
        np.testing.assert_array_equal(result["face"], self.faces)
        np.testing.assert_array_equal(result["periocular"], self.eyes)
        biometric_db.close_index()
        with self.assertRaises(security.DuplicateBiometric):
            biometric_db.save_face_embedding(2, self.faces[0])
        biometric_db.save_face_embedding(2, -self.faces[0])
        with closing(db.get_db_connection()) as conn:
            self.assertFalse(biometric_db.has_periocular_columns(conn))
            self.assertEqual(conn.execute("SELECT count(*) FROM users").fetchone()[0], 3)

    def test_concurrent_duplicate(self):
        def enroll(user):
            try:
                biometric_db.save_face_embedding(user, self.faces[0])
                return True
            except security.DuplicateBiometric:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(enroll, (1, 2))), [False, True])

    def test_legacy_migration_is_idempotent(self):
        def raw_blob():
            with closing(db.get_db_connection()) as conn:
                return conn.execute("SELECT embedding_path FROM face_profiles").fetchone()[0]
        with closing(db.get_db_connection()) as conn, conn:
            conn.execute("INSERT INTO face_profiles(user_id, embedding_path) VALUES (?,?)",
                         (1, self.faces[0].tobytes()))
        migrate(self.database)
        after = raw_blob()
        self.assertTrue(after.startswith(security.MAGIC))
        migrate(self.database)
        self.assertEqual(raw_blob(), after)
        np.testing.assert_array_equal(biometric_db.get_face_embedding(1), self.faces[0])

    def test_pending_and_missing_key_fail_closed(self):
        biometric_db.save_face_embedding(1, self.faces[0])
        with security.state_db() as conn:
            security.set_purge_state(conn, "pending")
        with self.assertRaises(security.BiometricUnavailable):
            biometric_db.get_face_embedding(1)
        with security.state_db() as conn:
            security.set_purge_state(conn, "active")
        security.key_path().unlink()
        with self.assertRaises(security.BiometricUnavailable):
            biometric_db.get_face_embedding(1)

    def test_second_worker_rejected(self):
        with security.single_worker():
            with self.assertRaises(security.BiometricUnavailable):
                with security.single_worker():
                    self.fail("Duplicate worker acquired lock.")