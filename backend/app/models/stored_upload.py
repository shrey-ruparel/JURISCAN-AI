from datetime import datetime

from sqlalchemy import DateTime, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StoredUpload(Base):
    """Encrypted upload envelope kept in the database.

    Used when ``DOCUMENT_STORAGE=database`` (hosts without a persistent disk).
    The bytes are the same encrypted envelope the disk backend writes; the
    plaintext never reaches this table.
    """

    __tablename__ = "stored_uploads"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    envelope: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
