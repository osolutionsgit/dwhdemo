import csv
import json
from datetime import datetime, timedelta, timezone
from random import randint, choice, random, shuffle
from typing import Optional
import sys
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.ecommerce import Customer, Product, Order, OrderItem, Base

class WebLogGenerator:
    """
    Generates realistic web logs based on actual database records.
    
    Event-Page Mapping:
    - homepage: page_view
    - search: page_view, product_search, product_filter
    - product_detail: page_view, product_search, add_to_cart, review_submitted
    - cart: page_view, add_to_cart, remove_from_cart
    - checkout: page_view, checkout_start, checkout_complete, add_to_cart, remove_from_cart
    
    Event Sequences:
    - remove_from_cart: must be preceded by add_to_cart (same product_id, earlier timestamp)
    - checkout_complete: must be preceded by checkout_start and add_to_cart
    """

    EVENT_PAGE_MAP = {
        "homepage": ["page_view"],
        "search": ["page_view", "product_search", "product_filter"],
        "product_detail": ["page_view", "product_search", "add_to_cart", "review_submitted"],
        "cart": ["page_view", "add_to_cart", "remove_from_cart"],
        "checkout": ["page_view", "checkout_start", "checkout_complete", "add_to_cart", "remove_from_cart"],
    }

    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def get_all_customers(self):
        """Fetch all customers from the database."""
        return self.session.query(Customer).all()

    def get_all_products(self):
        """Fetch all products from the database."""
        return self.session.query(Product).all()

    def get_all_orders(self):
        """Fetch all orders from the database."""
        return self.session.query(Order).all()

    def generate_event_id(self):
        """Generate a unique event ID."""
        return f"evt_{randint(100000, 999999)}"

    def generate_weblog_entry(
        self,
        timestamp: datetime,
        customer: Customer,
        page: str,
        event_type: str,
        product_id: Optional[int] = None,
        session_id: Optional[str] = None,
    ) -> dict:
        """Create a single weblog entry."""
        return {
            "event_id": self.generate_event_id(),
            "timestamp": timestamp.isoformat(),
            "customer_id": customer.customer_id,
            "email": customer.email,
            "page": page,
            "event_type": event_type,
            "product_id": product_id,
            "session_id": session_id or f"sess_{randint(100000, 999999)}",
            "user_agent": choice([
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            ]),
            "ip_address": f"{randint(1, 255)}.{randint(0, 255)}.{randint(0, 255)}.{randint(0, 255)}",
        }

    def generate_order_weblog_entries(self, order: Order, products: list) -> list:
        """
        Generate weblog entries for an actual order from the database.
        
        Sequence:
        1. browse → product pages with page_view
        2. add products to cart → add_to_cart events
        3. navigate to checkout → checkout_start
        4. complete checkout → checkout_complete
        """
        entries = []
        session_id = f"sess_{randint(100000, 999999)}"
        
        # Order date as base timestamp
        base_time = order.order_date - timedelta(hours=randint(1, 4))

        # 1. Browse product pages and search
        for _ in range(randint(2, 5)):
            entries.append(
                self.generate_weblog_entry(
                    timestamp=base_time,
                    customer=order.customer,
                    page="search",
                    event_type="product_search",
                    session_id=session_id,
                )
            )
            base_time += timedelta(seconds=randint(5, 30))

        # 2. Visit product detail pages and add items to cart
        product_times = {}  # Track when each product was added for remove_from_cart validation
        for order_item in order.order_items:
            product = order_item.product

            # page_view on product detail
            entries.append(
                self.generate_weblog_entry(
                    timestamp=base_time,
                    customer=order.customer,
                    page="product_detail",
                    event_type="page_view",
                    product_id=product.product_id,
                    session_id=session_id,
                )
            )
            base_time += timedelta(seconds=randint(10, 60))

            # add_to_cart
            add_to_cart_time = base_time
            product_times[product.product_id] = add_to_cart_time
            entries.append(
                self.generate_weblog_entry(
                    timestamp=add_to_cart_time,
                    customer=order.customer,
                    page="product_detail",
                    event_type="add_to_cart",
                    product_id=product.product_id,
                    session_id=session_id,
                )
            )
            base_time += timedelta(seconds=randint(5, 20))

        # 3. Optional: remove some items from cart (with preceding add_to_cart)
        removable_products = list(product_times.keys())
        if removable_products and random() > 0.6:
            for _ in range(randint(0, min(2, len(removable_products)))):
                remove_product = choice(removable_products)
                entries.append(
                    self.generate_weblog_entry(
                        timestamp=base_time,
                        customer=order.customer,
                        page="cart",
                        event_type="remove_from_cart",
                        product_id=remove_product,
                        session_id=session_id,
                    )
                )
                base_time += timedelta(seconds=randint(10, 40))

        # 4. View cart and proceed to checkout
        entries.append(
            self.generate_weblog_entry(
                timestamp=base_time,
                customer=order.customer,
                page="cart",
                event_type="page_view",
                session_id=session_id,
            )
        )
        base_time += timedelta(seconds=randint(20, 60))

        # 5. Checkout flow
        entries.append(
            self.generate_weblog_entry(
                timestamp=base_time,
                customer=order.customer,
                page="checkout",
                event_type="checkout_start",
                session_id=session_id,
            )
        )
        base_time += timedelta(seconds=randint(30, 120))

        # checkout_complete (should match order_date or be very close)
        entries.append(
            self.generate_weblog_entry(
                timestamp=order.order_date,
                customer=order.customer,
                page="checkout",
                event_type="checkout_complete",
                session_id=session_id,
            )
        )

        return entries

    def generate_random_customer_sessions(self, customers: list, products: list, num_sessions: int = 50) -> list:
        """
        Generate random browsing sessions for customers who didn't make orders.
        These are purely exploratory sessions without conversions.
        """
        entries = []
        
        for _ in range(num_sessions):
            customer = choice(customers)
            session_id = f"sess_{randint(100000, 999999)}"
            base_time = datetime.now(timezone.utc) - timedelta(days=randint(0, 30))

            # Random browsing path
            num_events = randint(3, 15)
            for _ in range(num_events):
                page = choice(list(self.EVENT_PAGE_MAP.keys()))
                allowed_events = self.EVENT_PAGE_MAP[page]
                event_type = choice(allowed_events)
                product_id = choice(products).product_id if event_type != "page_view" else None

                entries.append(
                    self.generate_weblog_entry(
                        timestamp=base_time,
                        customer=customer,
                        page=page,
                        event_type=event_type,
                        product_id=product_id,
                        session_id=session_id,
                    )
                )
                base_time += timedelta(seconds=randint(5, 120))

        return entries

    def generate_all(self, output_jsonl: str = "web_logs.jsonl", output_csv: str = "web_logs.csv"):
        """
        Generate complete weblog dataset combining order-based and random sessions.
        """
        print("Fetching database records...")
        customers = self.get_all_customers()
        products = self.get_all_products()
        orders = self.get_all_orders()

        if not customers or not products:
            raise ValueError("No customers or products found in the database. Run populate.py first.")

        print(f"Found {len(customers)} customers, {len(products)} products, {len(orders)} orders")

        all_entries = []

        # Generate weblog entries for all actual orders
        print(f"Generating weblog entries for {len(orders)} orders...")
        for order in orders:
            order_entries = self.generate_order_weblog_entries(order, products)
            all_entries.extend(order_entries)

        # Generate random browsing sessions for additional activity
        random_sessions = self.generate_random_customer_sessions(customers, products, num_sessions=50)
        all_entries.extend(random_sessions)

        # Sort by timestamp
        all_entries.sort(key=lambda x: x["timestamp"])

        print(f"Generated {len(all_entries)} total weblog entries")

        # Write JSONL
        print(f"Writing to {output_jsonl}...")
        with open(output_jsonl, "w") as f:
            for entry in all_entries:
                f.write(json.dumps(entry) + "\n")

        # Write CSV
        print(f"Writing to {output_csv}...")
        if all_entries:
            keys = all_entries[0].keys()
            with open(output_csv, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(all_entries)

        print(f"✓ Web logs generated successfully")
        self.session.close()
