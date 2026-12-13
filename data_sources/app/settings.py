from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
#####
class Settings(BaseSettings):
    # # Directories
    base_dir: Path = BASE_DIR
    marketing_data_dir: Path = BASE_DIR / "generated_data" / "marketing"
    weblogs_dir: Path = BASE_DIR / "generated_data" / "weblogs"
    # Database Setttings
    fake_db_url: str = "sqlite:///:memory:"

settings = Settings()
