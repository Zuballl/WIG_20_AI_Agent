from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime

import mysql.connector
from mysql.connector import MySQLConnection
from mysql.connector.cursor import MySQLCursor

from wig20_agent.core.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_USER


@contextmanager
def db_cursor() -> Iterator[tuple[MySQLConnection, MySQLCursor]]:
    conn = mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )
    cursor = conn.cursor()
    try:
        yield conn, cursor
    finally:
        cursor.close()
        conn.close()


def insert(prices: Sequence[float], names: Sequence[str], total_value: Sequence[int]) -> None:
    timestamp = datetime.now()

    if not (len(prices) == len(names) == len(total_value)):
        raise ValueError("prices, names and total_value must have the same length")

    conn: MySQLConnection | None = None
    try:
        with db_cursor() as (conn, cursor):
            for name, cap in zip(names, total_value):
                cursor.execute(
                    """
                    INSERT INTO Symbols (name, market_cap)
                    VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE market_cap = VALUES(market_cap)
                    """,
                    (name, cap),
                )

            for price, name in zip(prices, names):
                cursor.execute("SELECT id FROM Symbols WHERE name=%s", (name,))
                result = cursor.fetchone()

                if result:
                    symbol_id = result[0]
                    cursor.execute(
                        """
                        INSERT IGNORE INTO Prices (symbol_id, value, time)
                        VALUES (%s, %s, %s)
                        """,
                        (symbol_id, price, timestamp),
                    )
            conn.commit()
    except mysql.connector.Error as exc:
        if conn is not None:
            conn.rollback()
        raise RuntimeError(f"Database insert failed: {exc}") from exc
    finally:
        conn = None
