
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv
from sqlalchemy.ext.declarative import declarative_base





load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

#create connection to the database
engine = create_engine(DATABASE_URL)

#start a session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


#Base class for our models
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

    