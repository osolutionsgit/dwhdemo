from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    ForeignKey,
    Index,
    func,
    inspect,
    text
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.pool import NullPool
from datetime import datetime


Base = declarative_base()


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        Index("idx_customers_email", "email"),
    )

    customer_id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20))
    country = Column(String(2))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    orders = relationship("Order", back_populates="customer", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Customer(customer_id={self.customer_id}, email={self.email}, name={self.first_name} {self.last_name})>"


class Product(Base):
    __tablename__ = "products"
    product_id = Column(Integer, primary_key=True, autoincrement=True)
    product_name = Column(String(255), unique=True, nullable=False)
    category = Column(String(100))
    price = Column(Numeric(10, 2), nullable=False)
    stock_quantity = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    order_items = relationship("OrderItem", back_populates="product")

    def __repr__(self):
        return f"<Product(product_id={self.product_id}, product_name={self.product_name}, price={self.price})>"


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("idx_orders_customer_id", "customer_id"),
        Index("idx_orders_order_date", "order_date")
    )

    order_id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("customers.customer_id"), nullable=False)
    order_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    total_amount = Column(Numeric(12, 2))
    status = Column(String(50), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    customer = relationship("Customer", back_populates="orders")
    order_items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order(order_id={self.order_id}, customer_id={self.customer_id}, status={self.status})>"


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        Index("idx_order_items_order_id", "order_id"),
        Index("idx_order_items_product_id", "product_id")
    )

    order_item_id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.order_id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.product_id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    order = relationship("Order", back_populates="order_items")
    product = relationship("Product", back_populates="order_items")

    def __repr__(self):
        return f"<OrderItem(order_item_id={self.order_item_id}, order_id={self.order_id}, product_id={self.product_id}, quantity={self.quantity})>"

def init_db(db_url: str):
    """
    Create all tables in the database.
    
    Raises:
        RuntimeError: If tables already exist in the database.
    
    Args:
        db_url: Database URL (e.g., 'postgresql://user:pass@localhost/dbname')
    """
    engine = create_engine(db_url)
    # Check if tables already exist
    if Base.metadata.tables:
        inspector = inspect(engine)
        if inspector.get_table_names():
            raise RuntimeError(f"Database already initialized at {db_url}. Use init_or_reset_db() if you want to reinitialize it.")
    Base.metadata.create_all(engine)
    print(f"✓ Database initialized at {db_url}")
    return engine

def init_or_reset_db(db_url: str):
    """
    Drop all tables and reinitialize the database.
    
    WARNING: All data in the database will be lost.
    
    Args:
        db_url: Database URL (e.g., 'postgresql://user:pass@localhost/dbname')
    """
    engine = create_engine(db_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    print(f"✓ Database reset at {db_url}")
    return engine

def create_airflow_reader(
    admin_db_url: str,
    airflow_reader_username: str = "airflow_reader",
    airflow_reader_password: str = "airflow_reader_pass"
):
    """
    Create or update the airflow_reader user with read-only access.
    All logic in SQL; idempotent.
    """
    engine = create_engine(admin_db_url, poolclass=NullPool)
    
    with engine.connect() as conn:
        # Create user if not exists; update password if exists
        conn.execute(text(f"""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT FROM pg_catalog.pg_user WHERE usename = '{airflow_reader_username}'
                ) THEN
                    CREATE USER {airflow_reader_username} WITH PASSWORD '{airflow_reader_password}';
                    RAISE NOTICE 'Created user {airflow_reader_username}';
                ELSE
                    ALTER USER {airflow_reader_username} WITH PASSWORD '{airflow_reader_password}';
                    RAISE NOTICE 'Updated password for user {airflow_reader_username}';
                END IF;
            END $$;
        """))
        
        # Grant permissions (idempotent — grants are skipped if already assigned)
        conn.execute(text(f"""
            GRANT CONNECT ON DATABASE operational TO {airflow_reader_username};
            GRANT USAGE ON SCHEMA public TO {airflow_reader_username};
            GRANT SELECT ON ALL TABLES IN SCHEMA public TO {airflow_reader_username};
            ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO {airflow_reader_username};
        """))
        
        conn.commit()
        print(f"✓ {airflow_reader_username} user configured successfully")
