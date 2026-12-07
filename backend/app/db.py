"""Thread-safe, bounded MySQL connections shared by API requests and background jobs."""
from contextlib import contextmanager

import pymysql
from dbutils.pooled_db import PooledDB
from pymysql.cursors import DictCursor

from .config import DB, DB_POOL_SIZE
from .util import tz_offset_str


_POOL = PooledDB(
    creator=pymysql,
    mincached=0,
    maxcached=min(8, DB_POOL_SIZE),
    maxconnections=DB_POOL_SIZE,
    blocking=True,
    maxusage=1000,
    ping=1,
    **DB,
    charset="utf8mb4",
    cursorclass=DictCursor,
    autocommit=False,
    connect_timeout=5,
    read_timeout=20,
    write_timeout=20,
    init_command=f"SET time_zone='{tz_offset_str()}'",
)


def connect():
    return _POOL.connection()


@contextmanager
def conn():
    c = connect()
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


@contextmanager
def tx():
    """Transaction: commits on success, rolls back on any error."""
    c = connect()
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def q(c, sql, args=None):
    with c.cursor() as cur:
        cur.execute(sql, args or ())
        return list(cur.fetchall())


def q1(c, sql, args=None):
    rows = q(c, sql, args)
    return rows[0] if rows else None


def x(c, sql, args=None):
    """Run a write. Returns (affected_rows, last_insert_id)."""
    with c.cursor() as cur:
        n = cur.execute(sql, args or ())
        return n, cur.lastrowid
