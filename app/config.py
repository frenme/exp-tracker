import os

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./experiments.db")
    ARTIFACTS_DIR: str = os.getenv("ARTIFACTS_DIR", "./artifacts")
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", "100")) * 1024 * 1024  # MB to bytes
    
    class Config:
        env_file = ".env"

settings = Settings()