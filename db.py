from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    connect_args={
        "ssl": {
            "ssl_mode": "VERIFY_IDENTITY"
        }
    },
    pool_pre_ping=True,
    pool_recycle=280
)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()