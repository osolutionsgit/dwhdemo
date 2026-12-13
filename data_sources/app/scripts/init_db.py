from settings import settings
from models.ecommerce import init_db, create_airflow_reader


if __name__ == "__main__":
    try:
        init_db(db_url = settings.fake_db_url)
    except RuntimeError as e:
        print(e)
    
    create_airflow_reader(settings.fake_db_url)
