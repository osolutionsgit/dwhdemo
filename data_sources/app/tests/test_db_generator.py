# Run in project root: python -m pytest

import pytest
import os
from sqlalchemy.orm import Session
import tempfile

# Set up test database URL

TEST_DB_PATH = tempfile.gettempdir() + "/test_operational.db" # /tmp/test_operational.db
TEST_DB_URL = f"sqlite:///{TEST_DB_PATH}"

os.environ["FAKE_DB_URL"] = TEST_DB_URL # to prevent accidentally writing to app database

# Import generators and models
from generators.db import generate_customers, generate_products, generate_orders
from models.ecommerce import Base, Customer, Product, Order, OrderItem, init_db, init_or_reset_db


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh database for each test."""
    engine = init_or_reset_db(TEST_DB_URL)
    yield engine
    Base.metadata.drop_all(engine)


class TestGenerateCustomers:
    def test_generate_customers_count(self, test_db):
        """Test that the correct number of customers are created."""
        num_records = 25
        generate_customers(num_records=num_records, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        count = session.query(Customer).count()
        session.close()
        
        assert count == num_records, f"Expected {num_records} customers, got {count}"
    
    def test_generate_customers_default_count(self, test_db):
        """Test default number of customers (100)."""
        generate_customers(seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        count = session.query(Customer).count()
        session.close()
        
        assert count == 100
    
    def test_generate_customers_fields(self, test_db):
        """Test that customers have required fields."""
        generate_customers(num_records=5, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        customer = session.query(Customer).first()
        session.close()
        
        assert customer is not None
        assert customer.first_name is not None
        assert customer.last_name is not None
        assert customer.email is not None
        assert customer.phone is not None
        assert customer.country is not None


class TestGenerateProducts:
    def test_generate_products_count(self, test_db):
        """Test that the correct number of products are created."""
        num_records = 30
        generate_products(num_records=num_records, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        count = session.query(Product).count()
        session.close()
        
        assert count == num_records, f"Expected {num_records} products, got {count}"
    
    def test_generate_products_default_count(self, test_db):
        """Test default number of products (50)."""
        generate_products(seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        count = session.query(Product).count()
        session.close()
        
        assert count == 50
    
    def test_generate_products_fields(self, test_db):
        """Test that products have required fields."""
        generate_products(num_records=5, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        product = session.query(Product).first()
        session.close()
        
        assert product is not None
        assert product.product_name is not None
        assert product.category is not None
        assert product.price is not None
        assert product.stock_quantity is not None


class TestGenerateOrders:
    def test_generate_orders_count(self, test_db):
        """Test that the correct number of orders are created."""
        # First create customers and products
        generate_customers(num_records=20, seed=42, db_url=TEST_DB_URL)
        generate_products(num_records=15, seed=42, db_url=TEST_DB_URL)
        
        num_records = 100
        generate_orders(num_records=num_records, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        count = session.query(Order).count()
        session.close()
        
        assert count == num_records, f"Expected {num_records} orders, got {count}"
    
    def test_generate_orders_default_count(self, test_db):
        """Test default number of orders (500)."""
        generate_customers(num_records=50, seed=42, db_url=TEST_DB_URL)
        generate_products(num_records=30, seed=42, db_url=TEST_DB_URL)
        
        generate_orders(seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        count = session.query(Order).count()
        session.close()
        
        assert count == 500
    
    def test_generate_orders_fields(self, test_db):
        """Test that orders have required fields."""
        generate_customers(num_records=10, seed=42, db_url=TEST_DB_URL)
        generate_products(num_records=10, seed=42, db_url=TEST_DB_URL)
        generate_orders(num_records=5, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        order = session.query(Order).first()
        session.close()
        
        assert order is not None
        assert order.customer_id is not None
        assert order.order_date is not None
        assert order.total_amount is not None
        assert order.status is not None
    
    def test_generate_orders_with_order_items(self, test_db):
        """Test that orders have associated order items."""
        generate_customers(num_records=10, seed=42, db_url=TEST_DB_URL)
        generate_products(num_records=10, seed=42, db_url=TEST_DB_URL)
        generate_orders(num_records=20, seed=42, db_url=TEST_DB_URL)
        
        session = Session(test_db)
        
        order_items_count = session.query(OrderItem).count()
        assert order_items_count > 0, "No order items were created"
        
        # Verify each order has at least one item
        orders = session.query(Order).all()
        for order in orders:
            assert len(order.order_items) > 0, f"Order {order.order_id} has no items"
        
        session.close()

class TestInitDB:
    def test_init_db_raises_on_repeated_call(self, test_db):
        """Test that init_db raises an error when called on an already initialized database."""
        with pytest.raises(RuntimeError, match="Database already initialized"):
            init_db(TEST_DB_URL)


