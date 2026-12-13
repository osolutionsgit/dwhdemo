"""
Data generation module for operational database.
Generates fake customers, products, orders, and order items.
"""

import random
import os
from datetime import datetime, timedelta
from faker import Faker
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, DatabaseError, DataError

from models.ecommerce import Customer, Product, Order, OrderItem
from settings import settings

def get_db_connection(db_url: str = None):
    """
    Get SQLAlchemy engine connection.
    
    Args:
        db_url: Database URL (default: reads from DB_URL env variable)
    
    Returns:
        SQLAlchemy engine instance
    """
    if db_url is None:
        db_url = settings.fake_db_url # os.getenv("FAKE_DB_URL", "sqlite:///:memory:")
    return create_engine(db_url)

def generate_customers(num_records=100, seed=None, db_url: str = None):
    """
    Generate and insert fake customers into the database.
    
    Args:
        num_records: Number of customer records to create (default: 100)
        seed: Seed for Faker reproducibility (default: None)
        db_url: Database URL (default: reads from DB_URL env variable)
    """
    if seed is not None:
        Faker.seed(seed)
        random.seed(seed)
    
    fake = Faker()
    engine = get_db_connection(db_url)
    session = Session(engine)
    generated_emails = set()
    inserted = 0
    
    print(f"\n{'=' * 50}")
    print(f"Generating {num_records} customers...")
    print(f"{'=' * 50}\n")
    
    attempts = 0
    max_attempts = num_records * 10  # Prevent infinite loops
    
    while inserted < num_records and attempts < max_attempts:
        attempts += 1
        try:
            # Generate unique email
            email = fake.email()
            while email in generated_emails:
                email = fake.email()
            
            generated_emails.add(email)
            
            customer = Customer(
                first_name=fake.first_name(),
                last_name=fake.last_name(),
                email=email,
                phone=fake.phone_number(),
                country=fake.country_code()
            )
            session.add(customer)
            session.commit()
            inserted += 1
            print(f"✓ Inserted customer {inserted}/{num_records}")
            
        except (IntegrityError, DatabaseError, DataError) as e:
            session.rollback()
            print(f"⚠ Integrity constraint violation (retrying): {e}")
        except Exception as e:
            session.rollback()
            print(f"✗ Error inserting customer: {e}")
            raise
    
    session.close()
    
    if inserted < num_records:
        print(f"\n⚠ Only created {inserted}/{num_records} customers after {max_attempts} attempts\n")
    else:
        print(f"\n✓ Successfully created {inserted} customers\n")


def generate_products(num_records=50, seed=None, db_url: str = None):
    """
    Generate and insert fake products into the database.
    
    Args:
        num_records: Number of product records to create (default: 50)
        seed: Seed for Faker reproducibility (default: None)
        db_url: Database URL (default: reads from DB_URL env variable)
    """
    if seed is not None:
        Faker.seed(seed)
        random.seed(seed)
    
    fake = Faker()
    engine = get_db_connection(db_url)
    session = Session(engine)
    generated_names = set()
    inserted = 0
    
    categories = ["Electronics", "Clothing", "Home", "Sports", "Books", "Food"]
    
    print(f"\n{'=' * 50}")
    print(f"Generating {num_records} products...")
    print(f"{'=' * 50}\n")
    
    while inserted < num_records:
        try:
            # Generate unique product name
            product_name = f"{fake.word().capitalize()} {fake.word().capitalize()}"
            attempts = 0
            while product_name in generated_names and attempts < 100:
                product_name = f"{fake.word().capitalize()} {fake.word().capitalize()}"
                attempts += 1
            
            if product_name in generated_names:
                continue  # Skip if couldn't generate unique name after 100 attempts
            
            generated_names.add(product_name)
            
            product = Product(
                product_name=product_name,
                category=random.choice(categories),
                price=round(random.uniform(10, 500), 2),
                stock_quantity=random.randint(0, 1000)
            )
            session.add(product)
            session.commit()
            inserted += 1
            print(f"✓ Inserted product {inserted}/{num_records}")
            
        except (IntegrityError, DatabaseError, DataError) as e:
            session.rollback()
            print(f"⚠ Integrity constraint violation (retrying): {e}")
            continue
        except Exception as e:
            session.rollback()
            print(f"✗ Error inserting product: {e}")
            raise
    
    session.close()
    print(f"\n✓ Successfully created {inserted} products\n")


def generate_orders(num_records=500, seed=None, db_url: str = None):
    """
    Generate and insert fake orders with order items into the database.
    Requires customers and products to exist first.
    
    Args:
        num_records: Number of order records to create (default: 500)
        seed: Seed for Faker reproducibility (default: None)
        db_url: Database URL (default: reads from DB_URL env variable)
    """
    if seed is not None:
        Faker.seed(seed)
        random.seed(seed)
    
    fake = Faker()
    engine = get_db_connection(db_url)
    session = Session(engine)
    inserted = 0
    
    print(f"\n{'=' * 50}")
    print(f"Generating {num_records} orders...")
    print(f"{'=' * 50}\n")
    
    # Fetch all existing customers and products
    customers = session.query(Customer).all()
    products = session.query(Product).all()
    
    if not customers:
        print("✗ No customers found. Generate customers first.")
        session.close()
        return
    
    if not products:
        print("✗ No products found. Generate products first.")
        session.close()
        return
    
    statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
    
    while inserted < num_records:
        try:
            # Select random customer
            customer = random.choice(customers)
            
            # Generate order date within the last year
            order_date = fake.date_time_this_year()
            
            # Create order
            order = Order(
                customer_id=customer.customer_id,
                order_date=order_date,
                status=random.choice(statuses)
            )
            session.add(order)
            session.flush()  # Generate order_id before adding order items
            
            # Generate 1-5 order items per order
            num_items = random.randint(1, 5)
            total_amount = 0
            
            for _ in range(num_items):
                product = random.choice(products)
                quantity = random.randint(1, 10)
                unit_price = float(product.price)
                
                order_item = OrderItem(
                    order_id=order.order_id,
                    product_id=product.product_id,
                    quantity=quantity,
                    unit_price=unit_price
                )
                session.add(order_item)
                total_amount += quantity * unit_price
            
            # Update order total
            order.total_amount = round(total_amount, 2)
            session.commit()
            inserted += 1
            print(f"✓ Inserted order {inserted}/{num_records} with {num_items} items")
            
        except (IntegrityError, DatabaseError, DataError) as e:
            session.rollback()
            print(f"⚠ Integrity constraint violation (retrying): {e}")
            continue
        except Exception as e:
            session.rollback()
            print(f"✗ Error inserting order: {e}")
            raise
    
    session.close()
    print(f"\n✓ Successfully created {inserted} orders\n")
