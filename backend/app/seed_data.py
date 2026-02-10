from __future__ import annotations

"""
Simple script to create initial demo data:
- A few stores
- A few products per store
- Synthetic sales history for the last N days

Usage (from backend folder):
    python -m app.seed_data
"""

from datetime import date, timedelta
from random import randint

from sqlalchemy import select

from .database import SessionLocal, init_db
from .models import Store, Product, Sale


def ensure_stores_and_products(session) -> None:
    """Create a small set of stores and products if they don't exist."""
    existing = session.scalars(select(Store)).all()
    if existing:
        # Assume data already seeded
        return

    stores_data = [
        ("KFC Downtown", "City Center"),
        ("KFC Mall", "Shopping Mall"),
        ("KFC Airport", "Airport Terminal"),
    ]

    products_by_store = {
        "KFC Downtown": ["Original Chicken Bucket", "Spicy Wings", "Fries"],
        "KFC Mall": ["Zinger Burger", "Popcorn Chicken", "Fries"],
        "KFC Airport": ["Chicken Strips", "Coleslaw", "Family Bucket"],
    }

    store_objs: dict[str, Store] = {}
    for name, location in stores_data:
        store = Store(name=name, location=location)
        session.add(store)
        store_objs[name] = store

    session.flush()  # assign IDs

    for store_name, product_names in products_by_store.items():
        store = store_objs[store_name]
        for pname in product_names:
            product = Product(store_id=store.id, name=pname, category=None)
            session.add(product)

    session.commit()


def seed_sales_history(session, days: int = 7) -> None:
    """
    Create synthetic hourly sales history for the last `days` days
    for every product of every store.
    """
    stores = session.scalars(select(Store)).all()
    if not stores:
        return

    products = session.scalars(select(Product)).all()
    if not products:
        return

    # If we already have sales, don't duplicate
    existing_sales = session.scalars(select(Sale).limit(1)).first()
    if existing_sales:
        return

    today = date.today()
    start_date = today - timedelta(days=days)

    for single_date in (start_date + timedelta(days=i) for i in range(days)):
        for product in products:
            # assume all stores have products already linked by store_id
            for hour in range(9, 22):  # business hours 09:00-21:00
                # random-ish volume, higher around lunch/dinner
                if 12 <= hour <= 14 or 18 <= hour <= 20:
                    quantity = randint(20, 40)
                else:
                    quantity = randint(5, 15)

                sale = Sale(
                    store_id=product.store_id,
                    product_id=product.id,
                    date=single_date,
                    hour=hour,
                    quantity=quantity,
                )
                session.add(sale)

    session.commit()


def main() -> None:
    print("Initializing database and seeding demo data...")
    init_db()
    session = SessionLocal()
    try:
        ensure_stores_and_products(session)
        seed_sales_history(session, days=7)
        print("Seeding completed.")
    finally:
        session.close()


if __name__ == "__main__":
    main()

