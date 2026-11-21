
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Text,
    DateTime,
    Boolean
)
from sqlalchemy.sql import func

from backend.database import Base


class Repository(Base):

    __tablename__ = "repositories"

    # Local database ID
    id = Column(Integer, primary_key=True, index=True)

    # GitHub repository ID
    github_id = Column(BigInteger, unique=True, nullable=False, index=True)

    name = Column(String(255), nullable=False)

    full_name = Column(String(255), nullable=False, unique=True)

    owner = Column(String(255), nullable=False)

    github_url = Column(String(500), nullable=False)

    description = Column(Text, nullable=True)

    primary_language = Column(String(100), nullable=True)

    is_private = Column(Boolean, default=False, nullable=False)

    default_branch = Column(String(255), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
