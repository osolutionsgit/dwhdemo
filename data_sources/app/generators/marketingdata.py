import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from faker import Faker
from models.ecommerce import Customer

fake = Faker()

# Configuration
CHANNELS = ["email", "social_media", "paid_search", "organic_search", "referral", "direct"]
CAMPAIGNS = [
    "Summer Sale 2026",
    "Black Friday Early",
    "New Product Launch",
    "Customer Retention",
    "Holiday Campaign",
    "Flash Sale",
]
REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East"]


def get_customer_ids(db_url: str) -> list[int]:
    """Fetch all customer IDs from the database."""
    engine = create_engine(db_url)
    with Session(engine) as session:
        customer_ids = session.query(Customer.customer_id).all()
        return [cid[0] for cid in customer_ids]


def generate_campaign_data(
    output_dir: Path,
    db_url: str,
    filename: str = "campaigns.csv"
):
    """Generate marketing campaign performance data."""
    campaigns = []
    base_date = datetime.now(timezone.utc) - timedelta(days=90)

    output_file = output_dir / filename
    start_id = 1

    if output_file.exists():
        with open(output_file, "r", newline="") as f:
            reader = csv.DictReader(f)
            existing_ids = [
                int(row["campaign_id"])
                for row in reader
                if row.get("campaign_id")
            ]
            if existing_ids:
                start_id = max(existing_ids) + 1

    for i in range(24):  # 24 campaigns over 90 days
        campaign_date = base_date + timedelta(days=i * 3.75)
        campaign = {
            "campaign_id": start_id + i,
            "campaign_name": f"{random.choice(CAMPAIGNS)}",
            "channel": random.choice(CHANNELS),
            "region": random.choice(REGIONS),
            "start_date": campaign_date.strftime("%Y-%m-%d"),
            "end_date": (campaign_date + timedelta(days=14)).strftime("%Y-%m-%d"),
            "budget_usd": random.randint(500, 10000),
            "impressions": random.randint(10000, 500000),
            "clicks": random.randint(100, 50000),
            "conversions": random.randint(5, 5000),
            "revenue_usd": random.randint(100, 50000),
        }
        campaigns.append(campaign)

    file_exists = output_file.exists()

    with open(output_file, "a" if file_exists else "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=campaigns[0].keys())
        if not file_exists:
            writer.writeheader()
        writer.writerows(campaigns)

    print(f"✓ Generated {len(campaigns)} campaigns → {output_file}")


def generate_email_list(
    output_dir: Path,
    db_url: str,
    filename: str = "email_list.csv"
):
    """Generate email marketing list with engagement data."""
    customer_ids = get_customer_ids(db_url)
    emails = []
    used_pairs = set()

    output_file = output_dir / filename
    start_id = 1

    if output_file.exists():
        with open(output_file, "r", newline="") as f:
            reader = csv.DictReader(f)
            existing_ids = []
            for row in reader:
                if row.get("email_id"):
                    existing_ids.append(int(row["email_id"]))
                list_name = row.get("list_name")
                email_address = row.get("email_address")
                if list_name and email_address:
                    used_pairs.add((list_name, email_address))
            if existing_ids:
                start_id = max(existing_ids) + 1

    list_names = ["Newsletter", "Promotions", "VIP", "Abandoned Cart"]

    for i in range(500):
        total_sent = random.randint(10, 500)
        total_opens = random.randint(0, int(total_sent * 0.3))
        total_clicks = random.randint(0, int(total_opens * 0.2))

        list_name = random.choice(list_names)

        email_address = fake.email()
        while (list_name, email_address) in used_pairs:
            email_address = fake.email()
        used_pairs.add((list_name, email_address))

        email = {
            "email_id": start_id + i,
            "customer_id": random.choice(customer_ids) if random.random() > 0.3 else None,
            "email_address": email_address,
            "list_name": list_name,
            "subscribed_date": (
                datetime.now(timezone.utc) - timedelta(days=random.randint(1, 365))
            ).strftime("%Y-%m-%d"),
            "unsubscribed": random.choice([True, False]) if random.random() > 0.8 else False,
            "unsubscribe_date": (
                (datetime.now(timezone.utc) - timedelta(days=random.randint(1, 365))).strftime("%Y-%m-%d")
                if random.random() > 0.8
                else None
            ),
            "total_emails_sent": total_sent,
            "total_opens": total_opens,
            "total_clicks": total_clicks,
        }
        emails.append(email)

    file_exists = output_file.exists()

    with open(output_file, "a" if file_exists else "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=emails[0].keys())
        if not file_exists:
            writer.writeheader()
        writer.writerows(emails)

    print(f"✓ Generated {len(emails)} email subscribers → {output_file}")


def generate_customer_segments(
    output_dir: Path,
    db_url: str,
    filename: str = "customer_segments.csv"
):
    """Generate customer segmentation and persona data."""
    customer_ids = get_customer_ids(db_url)
    segments = []
    segment_names = ["High Value", "At Risk", "New", "Dormant", "VIP", "Casual Buyer"]

    for customer_id in customer_ids:
        segment = {
            "customer_id": customer_id,
            "segment": random.choice(segment_names),
            "lifetime_value_usd": random.randint(10, 50000),
            "purchase_frequency": random.randint(1, 100),
            "days_since_last_purchase": random.randint(0, 365),
            "avg_order_value_usd": random.randint(10, 500),
            "email_engagement_score": round(random.uniform(0, 1), 2),
            "churn_risk_score": round(random.uniform(0, 1), 2),
            "predicted_next_purchase_days": random.randint(1, 90),
            "snapshot_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }
        segments.append(segment)

    output_file = output_dir / filename
    with open(output_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=segments[0].keys())
        writer.writeheader()
        writer.writerows(segments)

    print(f"✓ Generated {len(segments)} customer segments → {output_file}")
