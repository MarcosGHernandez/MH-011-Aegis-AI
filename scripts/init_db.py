from backend.core.database import Base, engine, SessionLocal
from backend.models.models import User
from backend.api.auth import get_password_hash
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_db():
    logger.info("Creating tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Tables created successfully.")
    
    db = SessionLocal()
    # Create default SuperAdmin
    admin = db.query(User).filter(User.username == "admin").first()
    hashed_pw = get_password_hash("admin123")
    if not admin:
        logger.info("Creating default SuperAdmin user (admin:admin123)...")
        new_admin = User(username="admin", hashed_password=hashed_pw, role="superadmin")
        db.add(new_admin)
    else:
        logger.info("Updating SuperAdmin user with fast bcrypt hash...")
        admin.hashed_password = hashed_pw
    db.commit()
    
    db.close()

if __name__ == "__main__":
    init_db()
