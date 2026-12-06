
import sqlite3
from pathlib import Path

from .config import DATABASE_URL


DB_PATH = DATABASE_URL.replace("sqlite:///", "")


def get_connection():

    Path(DB_PATH).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():

    with get_connection() as db:

        db.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            is_active INTEGER DEFAULT 1

        )
        """)

        db.execute("""
        CREATE TABLE IF NOT EXISTS sales (

            order_id INTEGER PRIMARY KEY,
            order_date TEXT,
            region TEXT,
            product TEXT,
            category TEXT,
            quantity INTEGER,
            unit_price REAL,
            revenue REAL,
            customer_segment TEXT

        )
        """)

        count = db.execute(
            "SELECT COUNT(*) FROM sales"
        ).fetchone()[0]

        if count == 0:

            sample = [
                (1001,"2025-01-05","South","Laptop","Electronics",2,65000,130000,"Enterprise"),
                (1002,"2025-01-08","West","Phone","Electronics",5,22000,110000,"Consumer"),
                (1003,"2025-02-11","South","Desk","Furniture",4,12000,48000,"SMB"),
                (1004,"2025-02-18","North","Laptop","Electronics",3,65000,195000,"Enterprise"),
                (1005,"2025-03-02","East","Chair","Furniture",10,4500,45000,"SMB"),
                (1006,"2025-03-12","West","Monitor","Electronics",6,14000,84000,"Consumer"),
            ]

            db.executemany(
                "INSERT INTO sales VALUES (?,?,?,?,?,?,?,?,?)",
                sample
            )

        db.commit()
