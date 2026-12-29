from .config import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


# Database connection
# reference : //<user>:<password>@<host>:<port>/<url-path> - https://www.rfc-editor.org/info/rfc1738/#section-3.1
SQLALCHEMY_DATABASE_URL = f'postgresql://{settings.database_username}:{settings.database_password}@{settings.database_hostname}:{settings.database_port}/{settings.database_name}'

# Create engine -> starting point for any AQLAlchemy application
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Session local is a session factory -> it allows you to create a session (which is a means of communication with the db)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models - this is the parent class all database models inherit from ( keeps track of all the tables)
class Base(DeclarativeBase):
    pass

# Create a database connection for each request, then automatically close it
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
