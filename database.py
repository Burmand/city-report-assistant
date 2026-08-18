# Configure the database connection and provide database sessions
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session
from dotenv import load_dotenv
from collections.abc import Iterator

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

# Create SQLAlchemy's connection manager
engine = create_engine(DATABASE_URL)

# Classes inheriting from Base are database models
class Base(DeclarativeBase):
    pass

# Provide a temporary database session
def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session