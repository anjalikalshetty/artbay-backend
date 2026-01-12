from fastapi import FastAPI, HTTPException, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import jwt
import os
from database import get_db, User, Art, SessionLocal, Purchase, Review, Wishlist, Support
from models import RegisterIn, LoginIn, ArtIn, ArtOut, PurchaseIn, PurchaseOut, ReviewIn, ReviewOut, WishlistIn, WishlistOut, SupportIn, SupportOut

from passlib.context import CryptContext
from flask import Flask
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

if __name__ == "__main__":
    app.run()

pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)


app = FastAPI()

# Allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv("SECRET_KEY", "artverse-super-secret-key-2026")
bearer = HTTPBearer()

# Helpers
def hash_pw(pw: str) -> str:
    return pwd_context.hash(pw)

def verify_pw(pw: str, hashed: str) -> bool:
    return pwd_context.verify(pw, hashed)



def create_token(user_id: int) -> str:
    return jwt.encode({"user_id": user_id}, SECRET_KEY, algorithm="HS256")

def get_current_user(cred: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=["HS256"])
        user = db.query(User).filter(User.id == payload["user_id"]).first()
        if not user:
            raise HTTPException(401, "User not found")
        return user.id
    except jwt.ExpiredSignatureError:
       raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError:
      raise HTTPException(401, "Invalid token")

# Startup event to seed data
@app.on_event("startup")
def seed_data():
    db = SessionLocal()
    try:
        if db.query(Art).count() == 0:
            # Create a dummy user for seeded arts
            dummy_user = User(username="admin", email="admin@artverse.com", password_hash=hash_pw("admin"))
            db.add(dummy_user)
            db.commit()
            db.refresh(dummy_user)
            featured = [
                {"title": "Vibrant Flow", "artist": "Elena Rivers", "description": "Fluid abstract in fiery reds and blues", "price": 1200, "image_url": "https://thumbs.dreamstime.com/b/abstract-vibrant-colors-swirling-patterns-fiery-reds-bright-yellows-deep-blues-fluid-art-dynamic-composition-ai-generated-356542150.jpg", "category": "Painting", "owner_id": dummy_user.id, "stock": 5},
                {"title": "Liquid Grunge", "artist": "Max Fluid", "description": "High-resolution fluid paint textures", "price": 950, "image_url": "https://thumbs.dreamstime.com/b/fluid-grunge-abstract-art-dive-vibrant-paint-background-featuring-liquid-textures-blending-seamlessly-high-resolution-326164830.jpg", "category": "Painting", "owner_id": dummy_user.id, "stock": 3},
                {"title": "Victorian Armchair", "artist": "Antique Restorations", "description": "Restored Victorian-era armchair with original upholstery", "price": 2500, "image_url": "https://images.unsplash.com/photo-1586023492125-27b2c045efd7", "category": "Furniture", "owner_id": dummy_user.id, "stock": 1},
                {"title": "Roman Silver Coin", "artist": "Ancient Treasures", "description": "Authentic Roman Empire silver denarius", "price": 450, "image_url": "https://images.unsplash.com/photo-1610375461246-83df859d849d", "category": "Coins", "owner_id": dummy_user.id, "stock": 2}
                
            ]
            for art_data in featured:
                art = Art(**art_data)
                db.add(art)
            db.commit()
    finally:
        db.close()

# === AUTH ROUTES ===
@app.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(400, "Username taken")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "Email taken")
    user = User(username=data.username, email=data.email, password_hash=hash_pw(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Registered! Now login."}

@app.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_pw(data.password, user.password_hash):
        raise HTTPException(401, "Wrong username or password")
    token = create_token(user.id)
    return {"token": token, "username": data.username}

# === ART ROUTES ===
@app.get("/arts", response_model=List[ArtOut])
def get_arts(category: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Art)
    if category and category != "all":
        query = query.filter(Art.category == category)
    return query.all()

@app.post("/arts", response_model=ArtOut)
def create_art(art: ArtIn, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    new_art = Art(**art.dict(), owner_id=user_id)
    db.add(new_art)
    db.commit()
    db.refresh(new_art)
    return new_art

@app.put("/arts/{art_id}", response_model=ArtOut)
def update_art(art_id: int, art: ArtIn, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    db_art = db.query(Art).filter(Art.id == art_id).first()
    if not db_art:
        raise HTTPException(404, "Art not found")
    if db_art.owner_id != user_id:
        raise HTTPException(403, "You can only edit your own art")
    for key, value in art.dict().items():
        setattr(db_art, key, value)
    db.commit()
    db.refresh(db_art)
    return db_art

@app.delete("/arts/{art_id}")
def delete_art(art_id: int, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    db_art = db.query(Art).filter(Art.id == art_id).first()
    if not db_art:
        raise HTTPException(404, "Art not found")
    if db_art.owner_id != user_id:
        raise HTTPException(403, "You can only delete your own art")
    db.delete(db_art)
    db.commit()
    return {"message": "Deleted"}

# === PURCHASE ROUTES ===
@app.post("/purchases", response_model=PurchaseOut)
def create_purchase(purchase: PurchaseIn, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    art = db.query(Art).filter(Art.id == purchase.art_id).first()
    if not art:
        raise HTTPException(404, "Art not found")
    if art.stock < purchase.quantity:
        raise HTTPException(400, f"Not enough stock. Available: {art.stock}")
    
    total = art.price * purchase.quantity
    new_purchase = Purchase(
        art_id=purchase.art_id,
        buyer_id=user_id,
        quantity=purchase.quantity,
        total_price=total
    )
    art.stock -= purchase.quantity
    db.add(new_purchase)
    db.commit()
    db.refresh(new_purchase)
    return new_purchase

@app.get("/purchases", response_model=List[PurchaseOut])
def get_my_purchases(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Purchase).filter(Purchase.buyer_id == user_id).all()

@app.get("/purchases/{purchase_id}", response_model=PurchaseOut)
def get_purchase(purchase_id: int, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    purchase = db.query(Purchase).filter(Purchase.id == purchase_id).first()
    if not purchase:
        raise HTTPException(404, "Purchase not found")
    if purchase.buyer_id != user_id:
        raise HTTPException(403, "Not authorized")
    return purchase

# === REVIEW ROUTES ===
@app.post("/reviews", response_model=ReviewOut)
def create_review(review: ReviewIn, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    if review.rating < 1 or review.rating > 5:
        raise HTTPException(400, "Rating must be between 1 and 5")
    
    # Check if user already reviewed this art
    existing = db.query(Review).filter(Review.art_id == review.art_id, Review.user_id == user_id).first()
    if existing:
        raise HTTPException(400, "You already reviewed this artwork")
    
    new_review = Review(**review.dict(), user_id=user_id)
    db.add(new_review)
    db.commit()
    db.refresh(new_review)
    return new_review

@app.get("/reviews/{art_id}", response_model=List[ReviewOut])
def get_reviews(art_id: int, db: Session = Depends(get_db)):
    return db.query(Review).filter(Review.art_id == art_id).all()

@app.delete("/reviews/{review_id}")
def delete_review(review_id: int, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(404, "Review not found")
    if review.user_id != user_id:
        raise HTTPException(403, "Not authorized")
    db.delete(review)
    db.commit()
    return {"message": "Review deleted"}

# === WISHLIST ROUTES ===
@app.post("/wishlist", response_model=WishlistOut)
def add_to_wishlist(wishlist: WishlistIn, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    # Check if already in wishlist
    existing = db.query(Wishlist).filter(Wishlist.art_id == wishlist.art_id, Wishlist.user_id == user_id).first()
    if existing:
        raise HTTPException(400, "Already in wishlist")
    
    new_wishlist = Wishlist(**wishlist.dict(), user_id=user_id)
    db.add(new_wishlist)
    db.commit()
    db.refresh(new_wishlist)
    return new_wishlist

@app.get("/wishlist", response_model=List[WishlistOut])
def get_wishlist(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Wishlist).filter(Wishlist.user_id == user_id).all()

@app.delete("/wishlist/{art_id}")
def remove_from_wishlist(art_id: int, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    wishlist_item = db.query(Wishlist).filter(Wishlist.art_id == art_id, Wishlist.user_id == user_id).first()
    if not wishlist_item:
        raise HTTPException(404, "Not in wishlist")
    db.delete(wishlist_item)
    db.commit()
    return {"message": "Removed from wishlist"}

# === SUPPORT ROUTES ===
@app.post("/support", response_model=SupportOut)
def create_support_ticket(support: SupportIn, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    new_support = Support(**support.dict(), user_id=user_id)
    db.add(new_support)
    db.commit()
    db.refresh(new_support)
    return new_support

@app.get("/support", response_model=List[SupportOut])
def get_my_tickets(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Support).filter(Support.user_id == user_id).all()
import os

DATABASE_URL = os.environ.get("DATABASE_URL")

app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
