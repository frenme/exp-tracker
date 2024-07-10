from sqlalchemy import text
from .database import engine

def upgrade_database():
    """Apply database migrations"""
    try:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE experiments ADD COLUMN updated_at DATETIME"))
            conn.execute(text("ALTER TABLE experiments ADD COLUMN tags TEXT DEFAULT ''"))
            conn.commit()
            print("Database upgraded successfully")
    except Exception as e:
        print(f"Migration already applied or error: {e}")

if __name__ == "__main__":
    upgrade_database()