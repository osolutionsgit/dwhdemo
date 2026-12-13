import pytest
import os
import csv
import tempfile
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from datetime import datetime

# Set up test database URL
TEST_DB_PATH = tempfile.gettempdir() + "/test_marketing.db"
TEST_DB_URL = f"sqlite:///{TEST_DB_PATH}"

os.environ["FAKE_DB_URL"] = TEST_DB_URL

# Import generators and models
from generators.marketingdata import (
    generate_campaign_data,
    generate_email_list,
    generate_customer_segments,
    get_customer_ids,
)
from models.ecommerce import Base, Customer, init_or_reset_db


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh database for each test."""
    engine = init_or_reset_db(TEST_DB_URL)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture(scope="function")
def temp_output_dir():
    """Create a temporary output directory and clean up after test."""
    temp_dir = Path(tempfile.mkdtemp())
    yield temp_dir
    # Clean up all files in the directory
    for file in temp_dir.glob("*"):
        file.unlink()
    temp_dir.rmdir()


@pytest.fixture(scope="function")
def populated_db(test_db):
    """Populate the test database with sample customers."""
    engine = test_db
    with Session(engine) as session:
        customers = [
            Customer(
                first_name="Alice",
                last_name="Smith",
                email="alice@example.com",
                phone="555-0001",
                country="US",
            ),
            Customer(
                first_name="Bob",
                last_name="Johnson",
                email="bob@example.com",
                phone="555-0002",
                country="CA",
            ),
            Customer(
                first_name="Charlie",
                last_name="Brown",
                email="charlie@example.com",
                phone="555-0003",
                country="UK",
            ),
            Customer(
                first_name="Diana",
                last_name="Prince",
                email="diana@example.com",
                phone="555-0004",
                country="US",
            ),
            Customer(
                first_name="Eve",
                last_name="Wilson",
                email="eve@example.com",
                phone="555-0005",
                country="AU",
            ),
        ]
        session.add_all(customers)
        session.commit()
    yield engine


class TestGetCustomerIds:
    """Tests for get_customer_ids helper function."""

    def test_get_customer_ids_empty_database(self, test_db):
        """Test retrieving customer IDs from empty database."""
        customer_ids = get_customer_ids(TEST_DB_URL)
        assert customer_ids == []

    def test_get_customer_ids_populated_database(self, populated_db):
        """Test retrieving customer IDs from populated database."""
        customer_ids = get_customer_ids(TEST_DB_URL)
        assert len(customer_ids) == 5
        assert all(isinstance(cid, int) for cid in customer_ids)
        assert sorted(customer_ids) == [1, 2, 3, 4, 5]


class TestGenerateCampaignData:
    """Tests for generate_campaign_data function."""

    def test_generate_campaign_data_creates_file(self, populated_db, temp_output_dir):
        """Test that campaign data file is created."""
        filename = "test_campaigns.csv"
        generate_campaign_data(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        assert output_file.exists()
        assert output_file.stat().st_size > 0

    def test_generate_campaign_data_content(self, populated_db, temp_output_dir):
        """Test campaign data content and structure."""
        filename = "test_campaigns.csv"
        generate_campaign_data(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 24
        assert rows[0].keys() == {
            "campaign_id",
            "campaign_name",
            "channel",
            "region",
            "start_date",
            "end_date",
            "budget_usd",
            "impressions",
            "clicks",
            "conversions",
            "revenue_usd",
        }

    def test_generate_campaign_data_values(self, populated_db, temp_output_dir):
        """Test that campaign data values are reasonable."""
        filename = "test_campaigns.csv"
        generate_campaign_data(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # Check first row values
        first_row = rows[0]
        assert int(first_row["budget_usd"]) >= 500
        assert int(first_row["budget_usd"]) <= 10000
        assert int(first_row["impressions"]) >= 10000
        assert int(first_row["clicks"]) <= int(first_row["impressions"])

    def test_generate_campaign_data_default_filename(self, populated_db, temp_output_dir):
        """Test that default filename is used when not specified."""
        generate_campaign_data(temp_output_dir, TEST_DB_URL)

        output_file = temp_output_dir / "campaigns.csv"
        assert output_file.exists()


class TestGenerateEmailList:
    """Tests for generate_email_list function."""

    def test_generate_email_list_creates_file(self, populated_db, temp_output_dir):
        """Test that email list file is created."""
        filename = "test_email_list.csv"
        generate_email_list(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        assert output_file.exists()
        assert output_file.stat().st_size > 0

    def test_generate_email_list_content(self, populated_db, temp_output_dir):
        """Test email list content and structure."""
        filename = "test_email_list.csv"
        generate_email_list(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 500
        assert rows[0].keys() == {
            "email_id",
            "customer_id",
            "email_address",
            "list_name",
            "subscribed_date",
            "unsubscribed",
            "unsubscribe_date",
            "total_emails_sent",
            "total_opens",
            "total_clicks",
        }

    def test_generate_email_list_customer_ids_exist(self, populated_db, temp_output_dir):
        """Test that customer IDs in email list exist in database."""
        filename = "test_email_list.csv"
        generate_email_list(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # Get actual customer IDs from database
        customer_ids = get_customer_ids(TEST_DB_URL)

        # Check that all non-null customer_ids are in the database
        for row in rows:
            if row["customer_id"]:  # Skip None/empty values
                assert int(row["customer_id"]) in customer_ids

    def test_generate_email_list_engagement_metrics(self, populated_db, temp_output_dir):
        """Test that engagement metrics are reasonable."""
        filename = "test_email_list.csv"
        generate_email_list(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        first_row = rows[0]
        total_sent = int(first_row["total_emails_sent"])
        total_opens = int(first_row["total_opens"])
        total_clicks = int(first_row["total_clicks"])

        # All metrics should be non-negative
        assert total_sent >= 0
        assert total_opens >= 0
        assert total_clicks >= 0
        # Clicks should not exceed opens (if both are generated)
        if total_opens > 0:
            assert total_clicks <= total_opens

    def test_generate_email_list_default_filename(self, populated_db, temp_output_dir):
        """Test that default filename is used when not specified."""
        generate_email_list(temp_output_dir, TEST_DB_URL)

        output_file = temp_output_dir / "email_list.csv"
        assert output_file.exists()


class TestGenerateCustomerSegments:
    """Tests for generate_customer_segments function."""

    def test_generate_customer_segments_creates_file(self, populated_db, temp_output_dir):
        """Test that customer segments file is created."""
        filename = "test_segments.csv"
        generate_customer_segments(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        assert output_file.exists()
        assert output_file.stat().st_size > 0

    def test_generate_customer_segments_content(self, populated_db, temp_output_dir):
        """Test customer segments content and structure."""
        filename = "test_segments.csv"
        generate_customer_segments(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # Should have one row per customer in database
        assert len(rows) == 5
        assert rows[0].keys() == {
            "customer_id",
            "segment",
            "lifetime_value_usd",
            "purchase_frequency",
            "days_since_last_purchase",
            "avg_order_value_usd",
            "email_engagement_score",
            "churn_risk_score",
            "predicted_next_purchase_days",
            "snapshot_date",
        }

    def test_generate_customer_segments_customer_ids(self, populated_db, temp_output_dir):
        """Test that all database customers are in segments."""
        filename = "test_segments.csv"
        generate_customer_segments(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        segment_customer_ids = {int(row["customer_id"]) for row in rows}
        database_customer_ids = set(get_customer_ids(TEST_DB_URL))

        assert segment_customer_ids == database_customer_ids

    def test_generate_customer_segments_score_ranges(self, populated_db, temp_output_dir):
        """Test that engagement and churn scores are between 0 and 1."""
        filename = "test_segments.csv"
        generate_customer_segments(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        for row in rows:
            engagement_score = float(row["email_engagement_score"])
            churn_score = float(row["churn_risk_score"])

            assert 0 <= engagement_score <= 1
            assert 0 <= churn_score <= 1

    def test_generate_customer_segments_monetary_values(self, populated_db, temp_output_dir):
        """Test that monetary values are reasonable."""
        filename = "test_segments.csv"
        generate_customer_segments(temp_output_dir, TEST_DB_URL, filename=filename)

        output_file = temp_output_dir / filename
        with open(output_file, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        first_row = rows[0]
        ltv = int(first_row["lifetime_value_usd"])
        avg_order = int(first_row["avg_order_value_usd"])

        assert ltv >= 10
        assert ltv <= 50000
        assert avg_order >= 10
        assert avg_order <= 500

    def test_generate_customer_segments_default_filename(self, populated_db, temp_output_dir):
        """Test that default filename is used when not specified."""
        generate_customer_segments(temp_output_dir, TEST_DB_URL)

        output_file = temp_output_dir / "customer_segments.csv"
        assert output_file.exists()


class TestIntegration:
    """Integration tests for all marketing data generators."""

    def test_all_generators_with_custom_filenames(self, populated_db, temp_output_dir):
        """Test all generators with custom filenames."""
        campaign_file = "my_campaigns.csv"
        email_file = "my_emails.csv"
        segment_file = "my_segments.csv"

        generate_campaign_data(temp_output_dir, TEST_DB_URL, filename=campaign_file)
        generate_email_list(temp_output_dir, TEST_DB_URL, filename=email_file)
        generate_customer_segments(temp_output_dir, TEST_DB_URL, filename=segment_file)

        assert (temp_output_dir / campaign_file).exists()
        assert (temp_output_dir / email_file).exists()
        assert (temp_output_dir / segment_file).exists()
