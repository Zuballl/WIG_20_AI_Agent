from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta

import mysql.connector
from mysql.connector import MySQLConnection
from mysql.connector.cursor import MySQLCursorDict

from wig20_agent.core.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_USER


@contextmanager
def db_cursor_dict() -> Iterator[tuple[MySQLConnection, MySQLCursorDict]]:
    conn = mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )
    cursor = conn.cursor(dictionary=True)
    try:
        yield conn, cursor
    finally:
        cursor.close()
        conn.close()


def get_latest_stock_price(company_name: str) -> dict | None:
    try:
        with db_cursor_dict() as (_, cursor):
            query = """
                SELECT s.name, p.value as price
                FROM Prices p
                JOIN Symbols s ON p.symbol_id = s.id
                WHERE s.name = %s OR s.name LIKE %s
                ORDER BY CASE WHEN s.name = %s THEN 0 ELSE 1 END, p.time DESC
                LIMIT 1
            """
            cursor.execute(query, (company_name, f"%{company_name}%", company_name))
            return cursor.fetchone()
    except mysql.connector.Error as exc:
        raise RuntimeError(f"Database read failed: {exc}") from exc


def get_price_history(company_name: str, limit: int = 10) -> list[dict]:
    safe_limit = max(1, min(limit, 200))
    try:
        with db_cursor_dict() as (_, cursor):
            query = """
                SELECT s.name, p.value as price, p.time
                FROM Prices p
                JOIN Symbols s ON p.symbol_id = s.id
                WHERE s.name LIKE %s
                ORDER BY p.time DESC
                LIMIT %s
            """
            cursor.execute(query, (f"%{company_name}%", safe_limit))
            return cursor.fetchall()
    except mysql.connector.Error as exc:
        raise RuntimeError(f"Database read failed: {exc}") from exc


def get_latest_update_time(company_name: str | None = None) -> dict | None:
    try:
        with db_cursor_dict() as (_, cursor):
            if company_name:
                query = """
                    SELECT MAX(p.time) as latest_update
                    FROM Prices p
                    JOIN Symbols s ON p.symbol_id = s.id
                    WHERE s.name LIKE %s
                """
                cursor.execute(query, (f"%{company_name}%",))
            else:
                query = "SELECT MAX(time) as latest_update FROM Prices"
                cursor.execute(query)
            return cursor.fetchone()
    except mysql.connector.Error as exc:
        raise RuntimeError(f"Database read failed: {exc}") from exc


def get_top_by_market_cap(limit: int = 10) -> list[dict]:
    safe_limit = max(1, min(limit, 100))
    try:
        with db_cursor_dict() as (_, cursor):
            query = """
                SELECT name, market_cap
                FROM Symbols
                ORDER BY market_cap DESC
                LIMIT %s
            """
            cursor.execute(query, (safe_limit,))
            return cursor.fetchall()
    except mysql.connector.Error as exc:
        raise RuntimeError(f"Database read failed: {exc}") from exc


def get_biggest_recent_movers(window_minutes: int = 60, limit: int = 5) -> list[dict]:
    safe_window = max(1, min(window_minutes, 1440))
    safe_limit = max(1, min(limit, 50))
    cutoff = datetime.utcnow() - timedelta(minutes=safe_window)

    try:
        with db_cursor_dict() as (_, cursor):
            query = """
                WITH ranked AS (
                    SELECT
                        s.id as symbol_id,
                        s.name,
                        p.value,
                        p.time,
                        ROW_NUMBER() OVER (PARTITION BY s.id ORDER BY p.time ASC) as rn_first,
                        ROW_NUMBER() OVER (PARTITION BY s.id ORDER BY p.time DESC) as rn_last
                    FROM Prices p
                    JOIN Symbols s ON p.symbol_id = s.id
                    WHERE p.time >= %s
                ),
                first_last AS (
                    SELECT
                        f.name,
                        f.value as old_price,
                        l.value as new_price
                    FROM ranked f
                    JOIN ranked l ON f.symbol_id = l.symbol_id
                    WHERE f.rn_first = 1 AND l.rn_last = 1
                )
                SELECT
                    name,
                    old_price,
                    new_price,
                    ROUND(((new_price - old_price) / old_price) * 100, 4) as change_percent
                FROM first_last
                WHERE old_price > 0
                ORDER BY ABS(change_percent) DESC
                LIMIT %s
            """
            cursor.execute(query, (cutoff, safe_limit))
            return cursor.fetchall()
    except mysql.connector.Error as exc:
        raise RuntimeError(f"Database read failed: {exc}") from exc


def list_symbols(search: str | None = None) -> list[dict]:
    try:
        with db_cursor_dict() as (_, cursor):
            if search:
                query = """
                    SELECT name, market_cap
                    FROM Symbols
                    WHERE name LIKE %s
                    ORDER BY name ASC
                """
                cursor.execute(query, (f"%{search}%",))
            else:
                query = """
                    SELECT name, market_cap
                    FROM Symbols
                    ORDER BY name ASC
                """
                cursor.execute(query)
            return cursor.fetchall()
    except mysql.connector.Error as exc:
        raise RuntimeError(f"Database read failed: {exc}") from exc
