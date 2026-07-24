import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "shop.db"


def create_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            signup_date TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers(id),
            item TEXT NOT NULL,
            amount REAL NOT NULL,
            status TEXT NOT NULL,
            order_date TEXT NOT NULL
        )
        """
    )


def seed_data(conn: sqlite3.Connection) -> None:
    customers = [
        (1, "Alice Nguyen", "alice@example.com", "2023-01-15"),
        (2, "Bob Smith", "bob@example.com", "2023-02-20"),
        (3, "Carla Diaz", "carla@example.com", "2023-03-05"),
        (4, "David Lee", "david@example.com", "2023-03-30"),
        (5, "Erin O'Connor", "erin@example.com", "2023-04-11"),
        (6, "Farid Haidari", "farid@example.com", "2023-05-02"),
        (7, "Grace Kim", "grace@example.com", "2023-06-18"),
        (8, "Hassan Ali", "hassan@example.com", "2023-07-09"),
        (9, "Ivy Chen", "ivy@example.com", "2023-08-01"),
    ]
    conn.executemany(
        "INSERT INTO customers (id, name, email, signup_date) VALUES (?, ?, ?, ?)",
        customers,
    )

    orders = [
        (1, 1, "Wireless Mouse", 24.99, "delivered", "2023-02-01"),
        (2, 1, "Mechanical Keyboard", 89.50, "delivered", "2023-04-12"),
        (3, 1, "USB-C Hub", 34.00, "shipped", "2023-06-20"),
        (4, 2, "Monitor Stand", 45.75, "delivered", "2023-03-10"),
        (5, 3, "Laptop Sleeve", 19.99, "delivered", "2023-03-15"),
        (6, 3, "Webcam", 59.99, "cancelled", "2023-04-02"),
        (7, 4, "Desk Lamp", 27.50, "delivered", "2023-04-05"),
        (8, 4, "Noise Cancelling Headphones", 199.99, "shipped", "2023-05-22"),
        (9, 4, "Cable Organizer", 9.99, "delivered", "2023-06-01"),
        (10, 6, "Ergonomic Chair", 249.00, "delivered", "2023-05-18"),
        (11, 7, "External SSD 1TB", 109.99, "delivered", "2023-06-25"),
        (12, 7, "Phone Stand", 14.50, "shipped", "2023-07-30"),
        (13, 9, "Bluetooth Speaker", 79.99, "delivered", "2023-08-15"),
    ]
    conn.executemany(
        "INSERT INTO orders (id, customer_id, item, amount, status, order_date) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        orders,
    )


def main() -> None:
    DB_PATH.parent.mkdir(exist_ok=True)
    DB_PATH.unlink(missing_ok=True)

    conn = sqlite3.connect(DB_PATH)
    try:
        create_schema(conn)
        seed_data(conn)
        conn.commit()
    finally:
        conn.close()

    print(f"Seeded {DB_PATH}")


if __name__ == "__main__":
    main()
