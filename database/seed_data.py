import random
from datetime import date, datetime, timedelta

from faker import Faker
from sqlalchemy import text

from database.connection import get_engine

from bisect import bisect_right
from decimal import Decimal, ROUND_HALF_UP


fake = Faker("en_IN")

Faker.seed(42)
random.seed(42)

engine = get_engine()

def seed_categories():

    categories = [
        "Electronics",
        "Mobiles",
        "Computers",
        "Fashion",
        "Footwear",
        "Home Appliances",
        "Furniture",
        "Groceries",
        "Beauty",
        "Personal Care",
        "Sports",
        "Fitness",
        "Books",
        "Toys",
        "Automotive",
        "Kitchen",
        "Jewellery",
        "Pet Supplies",
        "Stationery",
        "Travel Accessories"
    ]

    records = [
        {
            "category_name": category,
            "description": f"Products related to {category}"
        }
        for category in categories
    ]

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM categories")
        ).scalar()

        if count > 0:
            print("Categories already exist. Skipping.")
            return

        connection.execute(
            text("""
                INSERT INTO categories (
                    category_name,
                    description
                )
                VALUES (
                    :category_name,
                    :description
                )
            """),
            records
        )

    print(f"Categories inserted: {len(records)}")


def seed_customers(n=10000):

    locations = {
        "Andhra Pradesh": [
            "Anantapur", "Tirupati", "Vijayawada",
            "Visakhapatnam", "Kurnool"
        ],
        "Telangana": [
            "Hyderabad", "Warangal", "Karimnagar"
        ],
        "Karnataka": [
            "Bengaluru", "Mysuru", "Mangaluru"
        ],
        "Tamil Nadu": [
            "Chennai", "Coimbatore", "Madurai"
        ],
        "Maharashtra": [
            "Mumbai", "Pune", "Nagpur"
        ],
        "Delhi": [
            "New Delhi"
        ],
        "Kerala": [
            "Kochi", "Thiruvananthapuram"
        ],
        "Gujarat": [
            "Ahmedabad", "Surat", "Vadodara"
        ]
    }

    records = []

    for i in range(1, n + 1):

        state = random.choice(list(locations.keys()))
        city = random.choice(locations[state])

        records.append({
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": f"customer{i}@example.com",
            "city": city,
            "state": state,
            "country": "India",
            "registration_date": fake.date_between(
                start_date=date(2022, 1, 1),
                end_date=date(2026, 10, 31)
            )
        })

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM customers")
        ).scalar()

        if count > 0:
            print("Customers already exist. Skipping.")
            return

        connection.execute(
            text("""
                INSERT INTO customers (
                    first_name,
                    last_name,
                    email,
                    city,
                    state,
                    country,
                    registration_date
                )
                VALUES (
                    :first_name,
                    :last_name,
                    :email,
                    :city,
                    :state,
                    :country,
                    :registration_date
                )
            """),
            records
        )

    print(f"Customers inserted: {len(records)}")

def seed_sellers(n=200):

    locations = [
        ("Hyderabad", "Telangana"),
        ("Bengaluru", "Karnataka"),
        ("Chennai", "Tamil Nadu"),
        ("Mumbai", "Maharashtra"),
        ("New Delhi", "Delhi"),
        ("Vijayawada", "Andhra Pradesh"),
        ("Kochi", "Kerala"),
        ("Ahmedabad", "Gujarat")
    ]

    records = []

    for i in range(n):

        city, state = random.choice(locations)

        records.append({
            "seller_name": fake.company(),
            "city": city,
            "state": state,
            "registration_date": fake.date_between(
                start_date=date(2020, 1, 1),
                end_date=date(2023, 12, 31)
            ),
            "rating": round(random.uniform(2.5, 5.0), 2)
        })

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM sellers")
        ).scalar()

        if count > 0:
            print("Sellers already exist. Skipping.")
            return

        connection.execute(
            text("""
                INSERT INTO sellers (
                    seller_name,
                    city,
                    state,
                    registration_date,
                    rating
                )
                VALUES (
                    :seller_name,
                    :city,
                    :state,
                    :registration_date,
                    :rating
                )
            """),
            records
        )

    print(f"Sellers inserted: {len(records)}")

def seed_products(n=2000):

    product_catalog = {
        "Electronics": ["Headphones", "Speaker", "Smartwatch", "Camera"],
        "Mobiles": ["Smartphone", "Mobile Charger", "Power Bank"],
        "Computers": ["Laptop", "Keyboard", "Mouse", "Monitor"],
        "Fashion": ["Shirt", "Jeans", "Jacket", "T-Shirt"],
        "Footwear": ["Sneakers", "Sandals", "Running Shoes"],
        "Home Appliances": ["Refrigerator", "Washing Machine", "Fan"],
        "Furniture": ["Chair", "Table", "Sofa", "Bed"],
        "Groceries": ["Rice", "Cooking Oil", "Sugar", "Tea"],
        "Beauty": ["Face Cream", "Lipstick", "Face Wash"],
        "Personal Care": ["Shampoo", "Soap", "Toothpaste"],
        "Sports": ["Cricket Bat", "Football", "Badminton Racket"],
        "Fitness": ["Dumbbell", "Yoga Mat", "Resistance Band"],
        "Books": ["Novel", "Textbook", "Biography"],
        "Toys": ["Puzzle", "Toy Car", "Building Blocks"],
        "Automotive": ["Car Cover", "Helmet", "Seat Cover"],
        "Kitchen": ["Mixer", "Pressure Cooker", "Frying Pan"],
        "Jewellery": ["Ring", "Necklace", "Bracelet"],
        "Pet Supplies": ["Pet Food", "Pet Bed", "Pet Collar"],
        "Stationery": ["Notebook", "Pen", "Pencil Set"],
        "Travel Accessories": ["Backpack", "Suitcase", "Travel Pillow"]
    }

    price_ranges = {
        "Electronics": (500, 30000),
        "Mobiles": (300, 80000),
        "Computers": (300, 100000),
        "Fashion": (300, 5000),
        "Footwear": (500, 8000),
        "Home Appliances": (1000, 60000),
        "Furniture": (1500, 50000),
        "Groceries": (50, 2000),
        "Beauty": (100, 3000),
        "Personal Care": (50, 1500),
        "Sports": (300, 10000),
        "Fitness": (300, 15000),
        "Books": (100, 2000),
        "Toys": (200, 5000),
        "Automotive": (200, 10000),
        "Kitchen": (200, 15000),
        "Jewellery": (500, 50000),
        "Pet Supplies": (100, 5000),
        "Stationery": (20, 1000),
        "Travel Accessories": (300, 10000)
    }

    brands = [
        "Nova", "Prime", "Urban", "Elite",
        "Smart", "Classic", "Zenith", "Fusion"
    ]

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM products")
        ).scalar()

        if count > 0:
            print("Products already exist. Skipping.")
            return

        categories = connection.execute(
            text("""
                SELECT category_id, category_name
                FROM categories
            """)
        ).mappings().all()

        sellers = connection.execute(
            text("""
                SELECT seller_id, registration_date
                FROM sellers
            """)
        ).mappings().all()

        records = []

        for i in range(1, n + 1):

            category = random.choice(categories)
            seller = random.choice(sellers)

            category_name = category["category_name"]

            product_type = random.choice(
                product_catalog[category_name]
            )

            brand = random.choice(brands)

            min_price, max_price = price_ranges[category_name]

            unit_price = round(
                random.uniform(min_price, max_price), 2
            )

            cost_price = round(
                unit_price * random.uniform(0.50, 0.85), 2
            )

            records.append({
                "product_name": f"{brand} {product_type} {i:04d}",
                "category_id": category["category_id"],
                "seller_id": seller["seller_id"],
                "unit_price": unit_price,
                "cost_price": cost_price,
                "created_date": fake.date_between(
                    start_date=max(
                        date(2024, 1, 1),
                        seller["registration_date"]
                    ),
                    end_date=date(2026, 6, 30)
                ),
                "is_active": random.random() < 0.95
            })

        connection.execute(
            text("""
                INSERT INTO products (
                    product_name,
                    category_id,
                    seller_id,
                    unit_price,
                    cost_price,
                    created_date,
                    is_active
                )
                VALUES (
                    :product_name,
                    :category_id,
                    :seller_id,
                    :unit_price,
                    :cost_price,
                    :created_date,
                    :is_active
                )
            """),
            records
        )

    print(f"Products inserted: {len(records)}")

def seed_warehouses():

    locations = [
        ("Hyderabad", "Telangana"),
        ("Bengaluru", "Karnataka"),
        ("Chennai", "Tamil Nadu"),
        ("Mumbai", "Maharashtra"),
        ("New Delhi", "Delhi"),
        ("Vijayawada", "Andhra Pradesh"),
        ("Kochi", "Kerala"),
        ("Ahmedabad", "Gujarat"),
        ("Pune", "Maharashtra"),
        ("Visakhapatnam", "Andhra Pradesh")
    ]

    records = []

    for city, state in locations:

        records.append({
            "warehouse_name": f"{city} Fulfillment Center",
            "city": city,
            "state": state,
            "capacity": random.randint(100000, 500000)
        })

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM warehouses")
        ).scalar()

        if count > 0:
            print("Warehouses already exist. Skipping.")
            return

        connection.execute(
            text("""
                INSERT INTO warehouses (
                    warehouse_name,
                    city,
                    state,
                    capacity
                )
                VALUES (
                    :warehouse_name,
                    :city,
                    :state,
                    :capacity
                )
            """),
            records
        )

    print(f"Warehouses inserted: {len(records)}")

def seed_orders(n=100000, batch_size=5000):

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2026, 10, 31, 23, 59, 59)

    statuses = [
        "Pending",
        "Confirmed",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    status_weights = [
        0.03,
        0.04,
        0.08,
        0.80,
        0.05
    ]

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM orders")
        ).scalar()

        if count > 0:
            print("Orders already exist. Skipping.")
            return

        customers = connection.execute(
            text("""
                SELECT
                    customer_id,
                    city,
                    state,
                    registration_date
                FROM customers
                WHERE registration_date <= '2026-10-31'
            """)
        ).mappings().all()

        if not customers:
            raise ValueError("No eligible customers found.")

        insert_query = text("""
            INSERT INTO orders (
                customer_id,
                order_date,
                order_status,
                shipping_city,
                shipping_state,
                shipping_cost,
                delivery_date
            )
            VALUES (
                :customer_id,
                :order_date,
                :order_status,
                :shipping_city,
                :shipping_state,
                :shipping_cost,
                :delivery_date
            )
        """)

        records = []

        for i in range(1, n + 1):

            customer = random.choice(customers)

            registration_datetime = datetime.combine(
                customer["registration_date"],
                datetime.min.time()
            )

            earliest_order_date = max(
                start_date,
                registration_datetime
            )

            order_date = fake.date_time_between(
                start_date=earliest_order_date,
                end_date=end_date
            )

            order_status = random.choices(
                statuses,
                weights=status_weights,
                k=1
            )[0]

            shipping_cost = random.choice([
                0, 0, 0, 49, 79, 99, 149
            ])

            delivery_date = None

            if order_status == "Delivered":

                delivery_date = order_date + timedelta(
                    days=random.randint(1, 10),
                    hours=random.randint(0, 12)
                )

                if delivery_date > end_date:
                    order_status = "Shipped"
                    delivery_date = None

            records.append({
                "customer_id": customer["customer_id"],
                "order_date": order_date,
                "order_status": order_status,
                "shipping_city": customer["city"],
                "shipping_state": customer["state"],
                "shipping_cost": shipping_cost,
                "delivery_date": delivery_date
            })

            if len(records) >= batch_size:

                connection.execute(
                    insert_query,
                    records
                )

                print(f"Orders processed: {i}/{n}")

                records.clear()

        if records:

            connection.execute(
                insert_query,
                records
            )

    print(f"Orders inserted: {n}")

def seed_order_items(batch_size=5000):

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM order_items")
        ).scalar()

        if count > 0:
            print("Order items already exist. Skipping.")
            return

        orders = connection.execute(
            text("""
                SELECT order_id, order_date
                FROM orders
                ORDER BY order_id
            """)
        ).mappings().all()

        products = connection.execute(
            text("""
                SELECT
                    product_id,
                    unit_price,
                    cost_price,
                    created_date
                FROM products
                ORDER BY created_date, product_id
            """)
        ).mappings().all()

        if not orders or not products:
            raise ValueError("Orders or products are missing.")

        product_dates = [
            product["created_date"]
            for product in products
        ]

        insert_query = text("""
            INSERT INTO order_items (
                order_id,
                product_id,
                quantity,
                unit_price,
                cost_price,
                discount_percent
            )
            VALUES (
                :order_id,
                :product_id,
                :quantity,
                :unit_price,
                :cost_price,
                :discount_percent
            )
        """)

        records = []
        total_items = 0

        for order in orders:

            eligible_count = bisect_right(
                product_dates,
                order["order_date"].date()
            )

            if eligible_count == 0:
                raise ValueError(
                    f"No eligible products for order "
                    f"{order['order_id']}"
                )

            number_of_items = random.choices(
                [1, 2, 3, 4, 5],
                weights=[10, 20, 40, 20, 10],
                k=1
            )[0]

            number_of_items = min(
                number_of_items,
                eligible_count
            )

            selected_indices = random.sample(
                range(eligible_count),
                number_of_items
            )

            for index in selected_indices:

                product = products[index]

                quantity = random.choices(
                    [1, 2, 3, 4, 5],
                    weights=[65, 20, 10, 3, 2],
                    k=1
                )[0]

                discount = random.choices(
                    [0, 5, 10, 15, 20, 25, 30],
                    weights=[30, 15, 20, 15, 10, 5, 5],
                    k=1
                )[0]

                records.append({
                    "order_id": order["order_id"],
                    "product_id": product["product_id"],
                    "quantity": quantity,
                    "unit_price": product["unit_price"],
                    "cost_price": product["cost_price"],
                    "discount_percent": discount
                })

                total_items += 1

                if len(records) >= batch_size:

                    connection.execute(
                        insert_query,
                        records
                    )

                    print(
                        f"Order items processed: {total_items}"
                    )

                    records.clear()

        if records:
            connection.execute(insert_query, records)

    print(f"Order items inserted: {total_items}")

def seed_payments(batch_size=5000):

    payment_methods = [
        "UPI",
        "Credit Card",
        "Debit Card",
        "Net Banking",
        "Cash on Delivery",
        "Wallet"
    ]

    method_weights = [
        40, 20, 10, 5, 20, 5
    ]

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM payments")
        ).scalar()

        if count > 0:
            print("Payments already exist. Skipping.")
            return

        orders = connection.execute(
            text("""
                SELECT
                    o.order_id,
                    o.order_date,
                    o.order_status,
                    o.delivery_date,
                    o.shipping_cost,

                    SUM(
                        oi.quantity * oi.unit_price *
                        (1 - oi.discount_percent / 100)
                    ) AS item_total

                FROM orders o

                JOIN order_items oi
                    ON o.order_id = oi.order_id

                GROUP BY
                    o.order_id,
                    o.order_date,
                    o.order_status,
                    o.delivery_date,
                    o.shipping_cost
            """)
        ).mappings().all()

        insert_query = text("""
            INSERT INTO payments (
                order_id,
                payment_date,
                amount,
                payment_method,
                payment_status
            )
            VALUES (
                :order_id,
                :payment_date,
                :amount,
                :payment_method,
                :payment_status
            )
        """)

        records = []
        total_payments = 0

        for order in orders:

            payment_method = random.choices(
                payment_methods,
                weights=method_weights,
                k=1
            )[0]

            order_status = order["order_status"]

            payment_date = order["order_date"]

            amount = (
                order["item_total"] +
                order["shipping_cost"]
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            if order_status == "Delivered":

                payment_status = "Success"

                if payment_method == "Cash on Delivery":
                    payment_date = order["delivery_date"]

            elif order_status == "Cancelled":

                if payment_method == "Cash on Delivery":
                    payment_status = "Failed"
                else:
                    payment_status = random.choice([
                        "Failed",
                        "Refunded"
                    ])

            elif order_status == "Pending":

                payment_status = random.choice([
                    "Pending",
                    "Failed"
                ])

            else:

                if payment_method == "Cash on Delivery":
                    payment_status = "Pending"
                else:
                    payment_status = "Success"

            records.append({
                "order_id": order["order_id"],
                "payment_date": payment_date,
                "amount": amount,
                "payment_method": payment_method,
                "payment_status": payment_status
            })

            total_payments += 1

            if len(records) >= batch_size:

                connection.execute(
                    insert_query,
                    records
                )

                print(
                    f"Payments processed: {total_payments}"
                )

                records.clear()

        if records:
            connection.execute(insert_query, records)

    print(f"Payments inserted: {total_payments}")

def seed_returns(n=15000, batch_size=5000):

    end_date = datetime(2026, 10, 31, 23, 59, 59)

    return_reasons = [
        "Damaged Product",
        "Wrong Item Delivered",
        "Product Not as Described",
        "Size Issue",
        "Quality Issue",
        "Defective Product",
        "Changed Mind",
        "Missing Accessories"
    ]

    reason_weights = [
        15, 10, 15, 15, 20, 10, 10, 5
    ]

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM returns")
        ).scalar()

        if count > 0:
            print("Returns already exist. Skipping.")
            return

        eligible_items = connection.execute(
            text("""
                SELECT
                    oi.order_item_id,
                    oi.quantity,
                    oi.unit_price,
                    oi.discount_percent,
                    o.delivery_date

                FROM order_items oi

                JOIN orders o
                    ON oi.order_id = o.order_id

                WHERE o.order_status = 'Delivered'
                    AND o.delivery_date IS NOT NULL
                    AND o.delivery_date <= '2026-10-30 23:59:59'
            """)
        ).mappings().all()

        if len(eligible_items) < n:
            raise ValueError(
                "Not enough eligible items for returns."
            )

        selected_items = random.sample(
            eligible_items,
            n
        )

        insert_query = text("""
            INSERT INTO returns (
                order_item_id,
                return_date,
                return_quantity,
                return_reason,
                refund_amount,
                return_status
            )
            VALUES (
                :order_item_id,
                :return_date,
                :return_quantity,
                :return_reason,
                :refund_amount,
                :return_status
            )
        """)

        records = []
        total_returns = 0

        for item in selected_items:

            max_days = min(
                30,
                (end_date - item["delivery_date"]).days
            )

            return_date = (
                item["delivery_date"] +
                timedelta(days=random.randint(1, max_days))
            )

            return_quantity = random.randint(
                1,
                item["quantity"]
            )

            return_status = random.choices(
                [
                    "Requested",
                    "Approved",
                    "Rejected",
                    "Completed"
                ],
                weights=[5, 10, 10, 75],
                k=1
            )[0]

            refund_amount = Decimal("0.00")

            if return_status == "Completed":

                refund_amount = (
                    Decimal(return_quantity)
                    * item["unit_price"]
                    * (
                        Decimal("1") -
                        item["discount_percent"] / Decimal("100")
                    )
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )

            records.append({
                "order_item_id": item["order_item_id"],
                "return_date": return_date,
                "return_quantity": return_quantity,
                "return_reason": random.choices(
                    return_reasons,
                    weights=reason_weights,
                    k=1
                )[0],
                "refund_amount": refund_amount,
                "return_status": return_status
            })

            total_returns += 1

            if len(records) >= batch_size:

                connection.execute(
                    insert_query,
                    records
                )

                print(
                    f"Returns processed: {total_returns}"
                )

                records.clear()

        if records:
            connection.execute(insert_query, records)

    print(f"Returns inserted: {total_returns}")

def seed_inventory(batch_size=5000):

    with engine.begin() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM inventory")
        ).scalar()

        if count > 0:
            print("Inventory already exists. Skipping.")
            return

        products = connection.execute(
            text("""
                SELECT product_id, created_date
                FROM products
            """)
        ).mappings().all()

        warehouses = connection.execute(
            text("""
                SELECT warehouse_id
                FROM warehouses
            """)
        ).mappings().all()

        if not products or not warehouses:
            raise ValueError(
                "Products or warehouses are missing."
            )

        insert_query = text("""
            INSERT INTO inventory (
                product_id,
                warehouse_id,
                stock_quantity,
                reorder_level,
                last_updated
            )
            VALUES (
                :product_id,
                :warehouse_id,
                :stock_quantity,
                :reorder_level,
                :last_updated
            )
        """)

        records = []
        total_inventory = 0

        for product in products:

            for warehouse in warehouses:

                stock_condition = random.choices(
                    [
                        "Out of Stock",
                        "Low Stock",
                        "Normal Stock",
                        "High Stock"
                    ],
                    weights=[5, 15, 65, 15],
                    k=1
                )[0]

                if stock_condition == "Out of Stock":
                    stock_quantity = 0

                elif stock_condition == "Low Stock":
                    stock_quantity = random.randint(1, 20)

                elif stock_condition == "Normal Stock":
                    stock_quantity = random.randint(21, 200)

                else:
                    stock_quantity = random.randint(201, 500)

                reorder_level = random.randint(10, 30)

                last_updated = fake.date_time_between(
                    start_date=datetime(2026, 10, 1),
                    end_date=datetime(2026, 10, 31, 23, 59, 59)
                )

                records.append({
                    "product_id": product["product_id"],
                    "warehouse_id": warehouse["warehouse_id"],
                    "stock_quantity": stock_quantity,
                    "reorder_level": reorder_level,
                    "last_updated": last_updated
                })

                total_inventory += 1

                if len(records) >= batch_size:

                    connection.execute(
                        insert_query,
                        records
                    )

                    print(
                        f"Inventory processed: {total_inventory}"
                    )

                    records.clear()

        if records:
            connection.execute(insert_query, records)

    print(f"Inventory inserted: {total_inventory}")

if __name__ == "__main__":

    print("\n===== DATA GENERATION STARTED =====\n")

    try:

        seed_categories()
        seed_customers()
        seed_sellers()
        seed_products()
        seed_warehouses()
        seed_orders()
        seed_order_items()
        seed_payments()
        seed_returns()
        seed_inventory()

        print("\n===== DATA GENERATION COMPLETED =====")

    finally:
        engine.dispose()