"""DOCUMENT_STORAGE=database keeps encrypted envelopes in Postgres, not on disk."""

from __future__ import annotations

import os

import pytest

from app.config import settings
from app.core.database import SessionLocal
from app.models import StoredUpload
from app.services import storage
from app.services.document_crypto import DocumentEncryptionError


@pytest.fixture
def database_storage(monkeypatch):
    monkeypatch.setattr(settings, "document_storage", "database")


def _store(data: bytes = b"%PDF-1.4 confidential contract") -> tuple[str, bytes, str]:
    dek = os.urandom(32)
    content_hash = storage.compute_content_hash(data)
    path = storage.save_upload(data, dek=dek, document_id=7, content_hash=content_hash)
    return path, dek, content_hash


def test_round_trip_through_database(database_storage):
    before = set(storage.upload_dir().iterdir())
    path, dek, content_hash = _store()

    assert path.startswith("db:")
    assert storage.is_managed_path(path)
    assert set(storage.upload_dir().iterdir()) == before  # nothing written to disk

    with SessionLocal() as db:
        row = db.get(StoredUpload, path[3:])
        assert row is not None
        assert b"confidential" not in row.envelope  # stored encrypted

    data = storage.read_upload(path, dek=dek, document_id=7, content_hash=content_hash)
    assert data == b"%PDF-1.4 confidential contract"


def test_delete_removes_row(database_storage):
    path, _, _ = _store()
    assert storage.delete_upload(path) is True
    with SessionLocal() as db:
        assert db.get(StoredUpload, path[3:]) is None


def test_missing_row_fails_cleanly(database_storage):
    path, dek, content_hash = _store()
    storage.delete_upload(path)
    with pytest.raises(DocumentEncryptionError):
        storage.read_upload(path, dek=dek, document_id=7, content_hash=content_hash)


@pytest.mark.parametrize("bad", ["db:", "db:../../etc/passwd", "db:XYZ", "db:" + "g" * 32])
def test_malformed_db_refs_are_rejected(bad):
    assert storage.is_managed_path(bad) is False
    assert storage.delete_upload(bad) is False


def test_single_encryption_key_and_hosted_database_url():
    import base64

    from app.config.settings import Settings

    key = base64.b64encode(os.urandom(32)).decode()
    configured = Settings(
        _env_file=None,
        app_env="production",
        secret_key="x" * 48,
        database_url="postgresql://user:pw@host.neon.tech/db?sslmode=require",
        document_encryption_keys="",
        document_encryption_active_key_id="",
        document_encryption_key=key,
    )
    assert configured.document_encryption_active_key_id == "v1"
    assert key in configured.document_encryption_keys
    assert configured.database_url.startswith("postgresql+psycopg://user:pw@host.neon.tech/db")
