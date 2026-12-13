import pytest
import os
import json
import csv
import tempfile
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import models and generator
from models.ecommerce import Base, Customer, Product, Order, OrderItem
from generators.weblogs import WebLogGenerator

# Set up test database URL
TEST_DB_PATH = os.path.join(tempfile.gettempdir(), "test_operational.db")
TEST_DB_URL = f"sqlite:///{TEST_DB_PATH}"

os.environ["FAKE_DB_URL"] = TEST_DB_URL


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh database for each test."""
    # Remove old test database if it exists
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
    
    engine = create_engine(TEST_DB_URL)
    Base.metadata.create_all(engine)
    yield engine
    
    # Cleanup
    Base.metadata.drop_all(engine)
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


@pytest.fixture(scope="function")
def temp_output_files():
    """Create temporary output files for each test."""
    temp_dir = tempfile.gettempdir()
    jsonl_path = os.path.join(temp_dir, f"test_web_logs_{datetime.now(timezone.utc).timestamp()}.jsonl")
    csv_path = os.path.join(temp_dir, f"test_web_logs_{datetime.now(timezone.utc).timestamp()}.csv")
    
    yield jsonl_path, csv_path
    
    # Cleanup
    if os.path.exists(jsonl_path):
        os.remove(jsonl_path)
    if os.path.exists(csv_path):
        os.remove(csv_path)


@pytest.fixture(scope="function")
def populated_db(test_db):
    """Populate test database with sample data."""
    Session = sessionmaker(bind=test_db)
    session = Session()
    
    # Create customers
    customers = [
        Customer(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="555-0001",
            country="US",
        ),
        Customer(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
            phone="555-0002",
            country="UK",
        ),
        Customer(
            first_name="Bob",
            last_name="Johnson",
            email="bob@example.com",
            phone="555-0003",
            country="CA",
        ),
    ]
    session.add_all(customers)
    session.commit()
    
    # Create products
    products = [
        Product(
            product_name="Laptop",
            category="Electronics",
            price=1200.00,
            stock_quantity=50,
        ),
        Product(
            product_name="Mouse",
            category="Electronics",
            price=25.00,
            stock_quantity=200,
        ),
        Product(
            product_name="Keyboard",
            category="Electronics",
            price=75.00,
            stock_quantity=150,
        ),
        Product(
            product_name="Monitor",
            category="Electronics",
            price=300.00,
            stock_quantity=80,
        ),
    ]
    session.add_all(products)
    session.commit()
    
    # Create orders with order items
    order_date = datetime.now(timezone.utc) - timedelta(days=5)
    order1 = Order(
        customer_id=customers[0].customer_id,
        order_date=order_date,
        total_amount=1225.00,
        status="completed",
    )
    
    order_item1 = OrderItem(
        order=order1,
        product_id=products[0].product_id,  # Laptop
        quantity=1,
        unit_price=1200.00,
    )
    order_item2 = OrderItem(
        order=order1,
        product_id=products[1].product_id,  # Mouse
        quantity=1,
        unit_price=25.00,
    )
    
    order2 = Order(
        customer_id=customers[1].customer_id,
        order_date=order_date + timedelta(days=2),
        total_amount=375.00,
        status="completed",
    )
    
    order_item3 = OrderItem(
        order=order2,
        product_id=products[2].product_id,  # Keyboard
        quantity=1,
        unit_price=75.00,
    )
    order_item4 = OrderItem(
        order=order2,
        product_id=products[3].product_id,  # Monitor
        quantity=1,
        unit_price=300.00,
    )
    
    session.add_all([order1, order2, order_item1, order_item2, order_item3, order_item4])
    session.commit()
    
    yield session, customers, products, [order1, order2]
    
    session.close()


class TestWebLogGeneratorInitialization:
    """Test WebLogGenerator initialization."""

    def test_initialization(self, test_db):
        """Test that WebLogGenerator initializes correctly."""
        generator = WebLogGenerator(TEST_DB_URL)
        assert generator.engine is not None
        assert generator.session is not None

    def test_event_page_map(self):
        """Test that EVENT_PAGE_MAP is correctly defined."""
        assert "homepage" in WebLogGenerator.EVENT_PAGE_MAP
        assert "search" in WebLogGenerator.EVENT_PAGE_MAP
        assert "product_detail" in WebLogGenerator.EVENT_PAGE_MAP
        assert "cart" in WebLogGenerator.EVENT_PAGE_MAP
        assert "checkout" in WebLogGenerator.EVENT_PAGE_MAP


class TestWebLogGeneratorDataFetching:
    """Test data fetching methods."""

    def test_get_all_customers(self, populated_db):
        """Test fetching all customers."""
        session, customers, _, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        fetched_customers = generator.get_all_customers()
        
        assert len(fetched_customers) == 3
        assert fetched_customers[0].email == "john@example.com"

    def test_get_all_products(self, populated_db):
        """Test fetching all products."""
        session, _, products, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        fetched_products = generator.get_all_products()
        
        assert len(fetched_products) == 4
        assert fetched_products[0].product_name == "Laptop"

    def test_get_all_orders(self, populated_db):
        """Test fetching all orders."""
        session, _, _, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        fetched_orders = generator.get_all_orders()
        
        assert len(fetched_orders) == 2


class TestWebLogGeneratorEventGeneration:
    """Test individual event generation."""

    def test_generate_event_id(self):
        """Test that event IDs are unique and properly formatted."""
        generator = WebLogGenerator(TEST_DB_URL)
        event_id1 = generator.generate_event_id()
        event_id2 = generator.generate_event_id()
        
        assert event_id1.startswith("evt_")
        assert event_id2.startswith("evt_")
        assert event_id1 != event_id2

    def test_generate_weblog_entry(self, populated_db):
        """Test generating a single weblog entry."""
        session, customers, _, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        timestamp = datetime.now(timezone.utc)
        entry = generator.generate_weblog_entry(
            timestamp=timestamp,
            customer=customers[0],
            page="product_detail",
            event_type="add_to_cart",
            product_id=1,
            session_id="test_session",
        )
        
        assert entry["event_id"].startswith("evt_")
        assert entry["customer_id"] == customers[0].customer_id
        assert entry["email"] == "john@example.com"
        assert entry["page"] == "product_detail"
        assert entry["event_type"] == "add_to_cart"
        assert entry["product_id"] == 1
        assert entry["session_id"] == "test_session"
        assert "user_agent" in entry
        assert "ip_address" in entry

    def test_weblog_entry_structure(self, populated_db):
        """Test that all required fields are present in a weblog entry."""
        session, customers, _, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        entry = generator.generate_weblog_entry(
            timestamp=datetime.now(timezone.utc),
            customer=customers[0],
            page="homepage",
            event_type="page_view",
        )
        
        required_fields = [
            "event_id", "timestamp", "customer_id", "email", "page",
            "event_type", "product_id", "session_id", "user_agent", "ip_address"
        ]
        for field in required_fields:
            assert field in entry


class TestWebLogGeneratorOrderLogs:
    """Test order-based weblog generation."""

    def test_generate_order_weblog_entries(self, populated_db):
        """Test generating weblog entries for an order."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        
        assert len(entries) > 0
        assert all(isinstance(e, dict) for e in entries)

    def test_order_weblog_contains_checkout_complete(self, populated_db):
        """Test that order weblog contains a checkout_complete event."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        
        event_types = [e["event_type"] for e in entries]
        assert "checkout_complete" in event_types

    def test_order_weblog_contains_checkout_start(self, populated_db):
        """Test that order weblog contains a checkout_start event before checkout_complete."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        
        event_types = [e["event_type"] for e in entries]
        assert "checkout_start" in event_types
        
        checkout_start_idx = event_types.index("checkout_start")
        checkout_complete_idx = event_types.index("checkout_complete")
        assert checkout_start_idx < checkout_complete_idx

    def test_order_weblog_contains_add_to_cart(self, populated_db):
        """Test that order weblog contains add_to_cart events."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        
        event_types = [e["event_type"] for e in entries]
        assert "add_to_cart" in event_types

    def test_add_to_cart_before_checkout_complete(self, populated_db):
        """Test that add_to_cart events occur before checkout_complete."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        
        add_to_cart_indices = [
            i for i, e in enumerate(entries) if e["event_type"] == "add_to_cart"
        ]
        checkout_complete_idx = next(
            i for i, e in enumerate(entries) if e["event_type"] == "checkout_complete"
        )
        
        assert all(idx < checkout_complete_idx for idx in add_to_cart_indices)

    def test_remove_from_cart_has_preceding_add_to_cart(self, populated_db):
        """Test that remove_from_cart events have a preceding add_to_cart for the same product."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        
        for i, entry in enumerate(entries):
            if entry["event_type"] == "remove_from_cart":
                product_id = entry["product_id"]
                # Find preceding add_to_cart for same product
                preceding_add = any(
                    entries[j]["event_type"] == "add_to_cart"
                    and entries[j]["product_id"] == product_id
                    and j < i
                    for j in range(i)
                )
                assert preceding_add, (
                    f"remove_from_cart for product {product_id} has no preceding add_to_cart"
                )

    def test_order_weblog_customer_consistency(self, populated_db):
        """Test that all entries in order weblog belong to the same customer."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        customer_ids = [e["customer_id"] for e in entries]
        
        assert all(cid == order.customer_id for cid in customer_ids)

    def test_order_weblog_timestamp_progression(self, populated_db):
        """Test that timestamps progress forward in order weblog."""
        session, _, products, orders = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        order = orders[0]
        entries = generator.generate_order_weblog_entries(order, products)
        timestamps = [datetime.fromisoformat(e["timestamp"]) for e in entries]
        
        for i in range(len(timestamps) - 1):
            assert timestamps[i] <= timestamps[i + 1]


class TestWebLogGeneratorRandomSessions:
    """Test random session generation."""

    def test_generate_random_sessions(self, populated_db):
        """Test generating random customer sessions."""
        session, customers, products, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        entries = generator.generate_random_customer_sessions(customers, products, num_sessions=10)
        
        assert len(entries) > 0
        assert all(isinstance(e, dict) for e in entries)

    def test_random_session_events_valid_pages(self, populated_db):
        """Test that random session events are on valid pages."""
        session, customers, products, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        entries = generator.generate_random_customer_sessions(customers, products, num_sessions=10)
        valid_pages = set(generator.EVENT_PAGE_MAP.keys())
        
        for entry in entries:
            assert entry["page"] in valid_pages

    def test_random_session_event_type_matches_page(self, populated_db):
        """Test that event types are valid for their pages."""
        session, customers, products, _ = populated_db
        generator = WebLogGenerator(TEST_DB_URL)
        
        entries = generator.generate_random_customer_sessions(customers, products, num_sessions=10)
        
        for entry in entries:
            page = entry["page"]
            event_type = entry["event_type"]
            allowed_events = generator.EVENT_PAGE_MAP[page]
            assert event_type in allowed_events, (
                f"Event type '{event_type}' not allowed on page '{page}'. "
                f"Allowed: {allowed_events}"
            )


class TestWebLogGeneratorFullGeneration:
    """Test the complete generation pipeline."""

    def test_generate_all(self, populated_db, temp_output_files):
        """Test complete weblog generation."""
        session, _, _, _ = populated_db
        jsonl_path, csv_path = temp_output_files
        
        generator = WebLogGenerator(TEST_DB_URL)
        generator.generate_all(output_jsonl=jsonl_path, output_csv=csv_path)
        
        assert os.path.exists(jsonl_path)
        assert os.path.exists(csv_path)
