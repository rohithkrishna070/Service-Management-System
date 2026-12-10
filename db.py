import os
from mysql.connector import pooling
from flask import g

_pool = None


def _get_pool():
    """Lazily initialize and return the shared MySQL connection pool."""
    global _pool
    if _pool is None:
        pool_size = int(os.getenv("DB_POOL_SIZE", "10"))
        _pool = pooling.MySQLConnectionPool(
            pool_name="weighcare_pool",
            pool_size=pool_size,
            pool_reset_session=True,
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            passwd=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
        )
    return _pool


def get_db():
    """Return a per-request pooled MySQL connection, creating one if needed."""
    db = g.get('db')
    if db is None or not db.is_connected():
        db = _get_pool().get_connection()
        g.db = db
    return db


def close_db(e=None):
    """Return the per-request MySQL connection back to the pool."""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()
