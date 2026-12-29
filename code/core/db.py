r"""Connexion unique à la base MySQL via PyMySQL (équivalent de App\Core\Database)."""
from contextlib import contextmanager

import pymysql
import pymysql.cursors

import config

_conn = None


def get():
    """Renvoie la connexion PDO-like (singleton), charset utf8mb4, autocommit comme PDO."""
    global _conn
    if _conn is None or not _conn.open:
        _conn = pymysql.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASS,
            database=config.DB_NAME,
            charset="utf8mb4",
            autocommit=True,
            cursorclass=pymysql.cursors.DictCursor,
        )
    return _conn


def query(sql, params=None):
    """Retourne toutes les lignes sous forme de listes de dicts."""
    with get().cursor() as cur:
        cur.execute(sql, params or ())
        return list(cur.fetchall())


def one(sql, params=None):
    """Retourne la première ligne (dict) ou None."""
    with get().cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone()


def scalar(sql, params=None):
    """Retourne la première colonne de la première ligne."""
    row = one(sql, params)
    return next(iter(row.values())) if row else None


def execute(sql, params=None):
    """Exécute INSERT/UPDATE/DELETE et retourne lastrowid."""
    with get().cursor() as cur:
        cur.execute(sql, params or ())
        return cur.lastrowid


def begin():
    get().autocommit(False)
    get().begin()


def commit():
    get().commit()
    get().autocommit(True)


def rollback():
    get().rollback()
    get().autocommit(True)


@contextmanager
def transaction():
    """Transaction explicite (begin / commit / rollback)."""
    begin()
    try:
        yield get()
    except Exception:
        rollback()
        raise
    else:
        commit()
