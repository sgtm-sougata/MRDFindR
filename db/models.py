from __future__ import annotations

from sqlalchemy import (
    Column,
    String,
    Text,
    Boolean,
    Integer,
    ForeignKey,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    identifier = Column(String, unique=True, nullable=False)
    createdAt = Column(String, nullable=False)
    metadata_json = Column('metadata', Text)
    password_hash = Column('password_hash', Text)


class Thread(Base):
    __tablename__ = "threads"

    id = Column(String, primary_key=True)
    createdAt = Column(String, nullable=False)
    userId = Column(String, ForeignKey("users.id"))
    name = Column(Text)
    userIdentifier = Column(Text)
    tags = Column(Text)
    metadata_json = Column('metadata', Text)


class Step(Base):
    __tablename__ = "steps"

    id = Column(String, primary_key=True)
    createdAt = Column(String, nullable=False)
    threadId = Column(String, ForeignKey("threads.id"))
    type = Column(Text)
    name = Column(Text)
    output = Column(Text)
    metadata_json = Column('metadata', Text)
    parentId = Column(Text)
    streaming = Column(Boolean)
    input = Column(Text)
    isError = Column(Boolean)
    start = Column(Text)
    end = Column(Text)
    defaultOpen = Column(Boolean)
    showInput = Column(Text)
    generation = Column(Text)
    waitForAnswer = Column(Boolean)
    tags = Column(Text)
    language = Column(Text)


class Element(Base):
    __tablename__ = "elements"

    id = Column(String, primary_key=True)
    threadId = Column(String, ForeignKey("threads.id"))
    type = Column(Text)
    chainlitKey = Column(Text)
    url = Column(Text)
    objectKey = Column(Text)
    name = Column(Text)
    display = Column(Text)
    size = Column(Integer)
    language = Column(Text)
    page = Column(Integer)
    forId = Column(Text)
    mime = Column(Text)
    props = Column(Text)


class Feedback(Base):
    __tablename__ = "feedbacks"

    id = Column(String, primary_key=True)
    forId = Column(String, ForeignKey("steps.id"))
    value = Column(Text)
    comment = Column(Text)


# Expose for Alembic env
target_metadata = Base.metadata
