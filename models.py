from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship


# ================= BASE =================
Base = declarative_base()

# ================= USER =================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True)
    email = Column(String(100), unique=True)
    password_hash = Column(String(255))
    role = Column(String(20), default="buyer")

    arts = relationship("Art", back_populates="owner")
    reviews = relationship("Review", back_populates="user")
    purchases = relationship("Purchase", back_populates="buyer")

# ================= ART =================
class Art(Base):
    __tablename__ = "arts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100))
    artist = Column(String(100))
    description = Column(Text)
    price = Column(Float)
    image_url = Column(String(500))
    category = Column(String(50))
    stock = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner_id = Column(Integer, ForeignKey("users.id"))

    owner = relationship("User", back_populates="arts")
    reviews = relationship("Review", back_populates="art")

# ================= PURCHASE =================
class Purchase(Base):
    __tablename__ = "purchases"

    id = Column(Integer, primary_key=True, index=True)
    art_id = Column(Integer, ForeignKey("arts.id"))
    buyer_id = Column(Integer, ForeignKey("users.id"))
    quantity = Column(Integer, default=1)
    total_price = Column(Float)
    status = Column(String(50), default="completed")
    purchase_date = Column(DateTime, default=datetime.utcnow)

    art = relationship("Art")
    buyer = relationship("User", back_populates="purchases")

# ================= REVIEW =================
class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    art_id = Column(Integer, ForeignKey("arts.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    rating = Column(Integer)
    comment = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    art = relationship("Art", back_populates="reviews")
    user = relationship("User", back_populates="reviews")

# ================= WISHLIST =================
class Wishlist(Base):
    __tablename__ = "wishlist"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    art_id = Column(Integer, ForeignKey("arts.id"))
    added_at = Column(DateTime, default=datetime.utcnow)

# ================= SUPPORT =================
class Support(Base):
    __tablename__ = "support"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    subject = Column(String(200))
    message = Column(Text)
    status = Column(String(50), default="open")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ================= Pydantic Schemas =================
from pydantic import BaseModel
from typing import Optional, List

class RegisterIn(BaseModel):
    username: str
    email: str
    password: str

class LoginIn(BaseModel):
    username: str
    password: str

class ArtIn(BaseModel):
    title: str
    artist: str
    description: Optional[str] = None
    price: float
    image_url: Optional[str] = None
    category: Optional[str] = None
    stock: Optional[int] = 1

class ArtOut(BaseModel):
    id: int
    title: str
    artist: str
    description: Optional[str]
    price: float
    image_url: Optional[str]
    category: Optional[str]
    stock: int
    owner_id: int
    created_at: datetime

    class Config:
        orm_mode = True

class PurchaseIn(BaseModel):
    art_id: int
    quantity: int = 1

class PurchaseOut(BaseModel):
    id: int
    art_id: int
    buyer_id: int
    quantity: int
    total_price: float
    status: str
    purchase_date: datetime

    class Config:
        orm_mode = True

class ReviewIn(BaseModel):
    art_id: int
    rating: int
    comment: Optional[str] = None

class ReviewOut(BaseModel):
    id: int
    art_id: int
    user_id: int
    rating: int
    comment: Optional[str]
    created_at: datetime

    class Config:
        orm_mode = True

class WishlistIn(BaseModel):
    art_id: int

class WishlistOut(BaseModel):
    id: int
    user_id: int
    art_id: int
    added_at: datetime

    class Config:
        orm_mode = True

class SupportIn(BaseModel):
    subject: str
    message: str

class SupportOut(BaseModel):
    id: int
    user_id: int
    subject: str
    message: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True