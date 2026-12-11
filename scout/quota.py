"""Persistent, conservative request accounting; no automatic quota resets."""
import hashlib
import json
import os
import sqlite3
from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path

request_budget = ContextVar('adzuna_request_budget', default=None)


@contextmanager
def connection():
    path = Path(os.getenv('ADZUNA_USAGE_DB', 'runs/adzuna-usage.sqlite3'))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS usage (account TEXT PRIMARY KEY, requests INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS cache (query TEXT PRIMARY KEY, payload TEXT NOT NULL)')
    db.commit()
    try:
        with db:
            yield db
    finally:
        db.close()


def account():
    return hashlib.sha256((os.getenv('ADZUNA_APP_ID', '') + ':' + os.getenv('ADZUNA_APP_KEY', '')).encode()).hexdigest()


def used():
    with connection() as db:
        row = db.execute('SELECT requests FROM usage WHERE account=?', (account(),)).fetchone()
    return row[0] if row else 0


def reserve():
    """Count before sending, including failed attempts. Serialize concurrent reservations."""
    budget = request_budget.get()
    if budget is not None and budget['remaining'] <= 0:
        return False
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('INSERT OR IGNORE INTO usage VALUES (?,0)', (account(),))
        count = db.execute('SELECT requests FROM usage WHERE account=?', (account(),)).fetchone()[0]
        if count >= int(os.getenv('ADZUNA_REQUEST_LIMIT', '25')):
            return False
        db.execute('UPDATE usage SET requests=requests+1 WHERE account=?', (account(),))
    if budget is not None:
        budget['remaining'] -= 1
    return True


def cache_key(query):
    return hashlib.sha256((account() + json.dumps(query, sort_keys=True)).encode()).hexdigest()


def cached(query):
    with connection() as db:
        row = db.execute('SELECT payload FROM cache WHERE query=?', (cache_key(query),)).fetchone()
    return json.loads(row[0]) if row else None


def save_cache(query, payload):
    with connection() as db:
        db.execute('INSERT OR REPLACE INTO cache VALUES (?,?)', (cache_key(query), json.dumps(payload)))
