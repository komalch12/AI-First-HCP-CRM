import sys
import os

# Ensure backend folder is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, engine
from app.models.base import Base
from app.models.user import User
from app.core.security import get_password_hash

# Ensure all tables are created
Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    email = "kc3139417@gmail.com"
    existing_user = db.query(User).filter(User.email == email).first()
    
    if not existing_user:
        print(f"Seeding default user: {email}...")
        default_user = User(
            email=email,
            hashed_password=get_password_hash("admin"),
            full_name="Dr. Komal",
            role="admin",
            is_active=True
        )
        db.add(default_user)
        db.commit()
        print("Default user created successfully. Password is 'admin'.")
    else:
        print(f"User {email} already exists in database.")
finally:
    db.close()
