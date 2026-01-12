from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, User, Art, Purchase, Review, Wishlist, Support

DATABASE_URL = "mysql+pymysql://artbay_user:artbay123@localhost:3306/artbay_db"


engine = create_engine(DATABASE_URL, echo=True)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

Base.metadata.create_all(bind=engine)
