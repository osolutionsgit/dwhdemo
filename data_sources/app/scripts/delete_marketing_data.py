import os
from settings import settings


if __name__ == "__main__":
    
    for file in settings.marketing_data_dir.glob("*.jsonl"):
        if file.is_file():
            file.unlink()
            print(f"Deleted {file}")

    for file in settings.marketing_data_dir.glob("*.csv"):
        if file.is_file():
            file.unlink()
            print(f"Deleted {file}")

