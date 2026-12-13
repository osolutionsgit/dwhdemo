from settings import settings
from models.ecommerce import init_or_reset_db


if __name__ == "__main__":
    init_or_reset_db(db_url = settings.fake_db_url)
