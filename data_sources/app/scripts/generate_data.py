from settings import settings
from generators.db import generate_customers, generate_orders, generate_products
from generators.weblogs import WebLogGenerator
from generators.marketingdata import generate_campaign_data, generate_customer_segments, generate_email_list


if __name__ == "__main__":
    # Generate db records
    generate_products(db_url = settings.fake_db_url)
    generate_customers(db_url = settings.fake_db_url)
    generate_orders(db_url = settings.fake_db_url)

    # Generate weblogs
    weblogs_generator = WebLogGenerator(db_url = settings.fake_db_url)
    weblogs_generator.generate_all(
        output_jsonl = str(settings.weblogs_dir / "web_logs.jsonl"),
        output_csv = str(settings.weblogs_dir / "web_logs.csv")
    )

    # Generate marketing data
    generate_campaign_data(
        output_dir = settings.marketing_data_dir,
        db_url = settings.fake_db_url
    )
    generate_email_list(
        output_dir = settings.marketing_data_dir,
        db_url = settings.fake_db_url
    )
    generate_customer_segments(
        output_dir = settings.marketing_data_dir,
        db_url = settings.fake_db_url
    )
