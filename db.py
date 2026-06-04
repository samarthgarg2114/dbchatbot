"""
db.py — PostgreSQL connection manager
Uses psycopg2. Configure via environment variables or .env file.
"""

import os
import psycopg2
import psycopg2.extras
import pandas as pd
from dotenv import load_dotenv

load_dotenv()  # loads .env if present

# ─── Connection Config ────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     os.getenv("DB_PORT",     "5432"),
    "dbname":   os.getenv("DB_NAME",     "real_estate"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", "password"),
}


def get_connection():
    """Return a new psycopg2 connection. Caller must close it."""
    return psycopg2.connect(**DB_CONFIG)


def test_connection():
    """Returns (True, 'OK') or (False, error_message)."""
    try:
        conn = get_connection()
        conn.close()
        return True, "OK"
    except Exception as e:
        return False, str(e)


def run_query(sql: str, params: tuple = ()) -> pd.DataFrame:
    """
    Execute a SELECT query and return results as a DataFrame.
    Returns empty DataFrame on error.
    """
    try:
        conn = get_connection()
        df = pd.read_sql_query(sql, conn, params=params)
        conn.close()
        return df
    except Exception as e:
        print(f"[DB ERROR] {e}")
        return pd.DataFrame()


def run_query_safe(sql: str, params: tuple = ()):
    """
    Returns (DataFrame, error_string).
    error_string is None on success.
    """
    try:
        conn = get_connection()
        df = pd.read_sql_query(sql, conn, params=params)
        conn.close()
        return df, None
    except Exception as e:
        return pd.DataFrame(), str(e)