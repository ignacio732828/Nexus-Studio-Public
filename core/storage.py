"""Acceso local compartido a las preferencias y perfiles."""
import os
import sqlite3
import threading
import uuid
import json
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("NEXUS_DATA_DIR", ROOT / "data"))
DB = DATA_DIR / "accounts.db"
SEED_PROFILES = (("openai", "ChatGPT Plus Principal"),
                 ("openai", "ChatGPT Plus Secundaria"),
                 ("google", "Gemini Plus"))
_INITIALIZE_LOCK = threading.RLock()


def _initialize():
    DB.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    previous_umask = os.umask(0o077)
    try:
        with sqlite3.connect(DB, timeout=10) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("""CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY, provider TEXT NOT NULL, name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(provider, name))""")
            columns = {row[1] for row in conn.execute("PRAGMA table_info(profiles)")}
            additions = {
            "public_id": "TEXT", "external_id": "TEXT", "auth_state": "TEXT NOT NULL DEFAULT 'pending'",
            "last_verified": "TEXT", "capabilities": "TEXT NOT NULL DEFAULT '[]'",
            "session_scope": "TEXT", "last_error": "TEXT", "identity_label": "TEXT",
            "plan": "TEXT", "models": "TEXT NOT NULL DEFAULT '[]'", "archived_at": "TEXT"
            }
            for name, kind in additions.items():
                if name not in columns:
                    conn.execute(f"ALTER TABLE profiles ADD COLUMN {name} {kind}")
            for row_id, in conn.execute("SELECT id FROM profiles WHERE public_id IS NULL"):
                conn.execute("UPDATE profiles SET public_id=? WHERE id=?", (str(uuid.uuid4()), row_id))
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_profiles_public_id ON profiles(public_id)")
            conn.execute("""CREATE TABLE IF NOT EXISTS app_state (
            key TEXT PRIMARY KEY, value TEXT)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS budget_snapshots (
            id INTEGER PRIMARY KEY, profile_id TEXT, provider TEXT NOT NULL,
            observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS budget_decisions (
            id INTEGER PRIMARY KEY, profile_id TEXT, operation TEXT NOT NULL,
            allowed INTEGER NOT NULL, mode TEXT NOT NULL, reason TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            # Seed only an empty database. Names remain editable after first launch.
            if conn.execute("SELECT 1 FROM profiles LIMIT 1").fetchone() is None:
                conn.executemany("INSERT OR IGNORE INTO profiles(provider,name) VALUES (?,?)", SEED_PROFILES)
            conn.execute("UPDATE profiles SET public_id=lower(hex(randomblob(16))) WHERE public_id IS NULL")
    finally:
        os.umask(previous_umask)
        if DB.exists():
            os.chmod(DB, 0o600)


def initialize():
    with _INITIALIZE_LOCK:
        _initialize()


def list_profiles(*, read_only=False):
    if read_only:
        connection = sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)
    else:
        initialize()
        connection = sqlite3.connect(DB, timeout=10)
    with closing(connection) as conn:
        conn.row_factory = sqlite3.Row
        result = []
        active = conn.execute("SELECT value FROM app_state WHERE key='active_profile'").fetchone()
        active_id = active[0] if active else None
        for row in conn.execute("""SELECT id,public_id,provider,name,status,external_id,auth_state,last_verified,
            capabilities,last_error,identity_label,plan,models,session_scope,
            EXISTS(SELECT 1 FROM budget_snapshots b WHERE b.profile_id=profiles.public_id) AS has_budget_history
            FROM profiles WHERE archived_at IS NULL ORDER BY id"""):
            item = dict(row)
            item["active"] = item["public_id"] == active_id
            try:
                item["capabilities"] = json.loads(item["capabilities"])
            except (TypeError, json.JSONDecodeError):
                item["capabilities"] = []
            try:
                item["models"] = json.loads(item["models"])
            except (TypeError, json.JSONDecodeError):
                item["models"] = []
            result.append(item)
        return result


def add_profile(provider, name):
    if not isinstance(provider, str) or not provider.strip() or not isinstance(name, str) or not name.strip():
        raise ValueError("Proveedor y nombre son obligatorios")
    initialize()
    with sqlite3.connect(DB, timeout=10) as conn:
        row = conn.execute("SELECT public_id,archived_at FROM profiles WHERE provider=? AND name=?",
                           (provider.strip(), name.strip())).fetchone()
        if row:
            if row[1] is not None:
                conn.execute("UPDATE profiles SET archived_at=NULL,auth_state='pending',external_id=NULL,last_verified=NULL,last_error=NULL,identity_label=NULL,plan=NULL,capabilities='[]',models='[]',session_scope=NULL WHERE public_id=?", (row[0],))
            return row[0]
        public_id = str(uuid.uuid4())
        conn.execute("INSERT INTO profiles(public_id,provider,name) VALUES (?,?,?)",
                     (public_id, provider.strip(), name.strip()))
        return public_id


def update_profile(public_id, *, name=None, external_id=None, auth_state=None,
                   last_verified=None, capabilities=None, last_error=None,
                   identity_label=None, plan=None, models=None, session_scope=None):
    allowed = {"name": name, "external_id": external_id, "auth_state": auth_state,
               "last_verified": last_verified, "capabilities": json.dumps(capabilities) if capabilities is not None else None,
               "last_error": last_error, "identity_label": identity_label, "plan": plan,
               "models": json.dumps(models) if models is not None else None, "session_scope": session_scope}
    changes = {key: value for key, value in allowed.items() if value is not None}
    if auth_state not in (None, "pending", "verified", "expired", "error"):
        raise ValueError("Estado de autenticación inválido")
    if not changes:
        return False
    with sqlite3.connect(DB, timeout=10) as conn:
        cursor = conn.execute("UPDATE profiles SET " + ",".join(f"{key}=?" for key in changes) + " WHERE public_id=?",
                              (*changes.values(), public_id))
        return cursor.rowcount == 1


def select_profile(public_id):
    with sqlite3.connect(DB, timeout=10) as conn:
        if conn.execute("SELECT 1 FROM profiles WHERE public_id=?", (public_id,)).fetchone() is None:
            raise ValueError("Perfil no encontrado")
        conn.execute("INSERT INTO app_state(key,value) VALUES('active_profile',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (public_id,))


def remove_profile(public_id):
    with sqlite3.connect(DB, timeout=10) as conn:
        # Archive the identity while retaining linked snapshots and audit history.
        conn.execute("UPDATE profiles SET archived_at=CURRENT_TIMESTAMP WHERE public_id=?", (public_id,))
        conn.execute("DELETE FROM app_state WHERE key='active_profile' AND value=?", (public_id,))


def get_app_state(key):
    """Read one non-secret application setting from the existing SQLite state table."""
    initialize()
    with closing(sqlite3.connect(DB, timeout=10)) as conn:
        return _read_app_state(conn, key)


def _read_app_state(conn, key):
    row = conn.execute("SELECT value FROM app_state WHERE key=?", (key,)).fetchone()
    if row is None:
        return None
    try:
        return json.loads(row[0])
    except (TypeError, json.JSONDecodeError) as error:
        raise ValueError("La configuración local guardada no es válida.") from error


def update_app_state(key, change):
    """Apply a local JSON edit while holding the SQLite write transaction."""
    if not isinstance(key, str) or not key or len(key) > 80:
        raise ValueError("La clave de configuración no es válida.")
    initialize()
    with closing(sqlite3.connect(DB, timeout=10)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        value = change(_read_app_state(conn, key))
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False)
        conn.execute("INSERT INTO app_state(key,value) VALUES(?,?) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, encoded))
        return value


def save_budget(profile_id, provider, payload, observed_at=None):
    with sqlite3.connect(DB, timeout=10) as conn:
        conn.execute("INSERT INTO budget_snapshots(profile_id,provider,observed_at,payload) VALUES (?,?,COALESCE(?,CURRENT_TIMESTAMP),?)",
                     (profile_id, provider, observed_at, json.dumps(payload, default=str)))
        conn.execute("""DELETE FROM budget_snapshots WHERE profile_id=? AND id NOT IN
            (SELECT id FROM budget_snapshots WHERE profile_id=? ORDER BY id DESC LIMIT 500)""",
            (profile_id, profile_id))


def recent_budgets(limit=20, profile_id=None):
    with sqlite3.connect(DB, timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        result=[]
        if profile_id is None:
            rows = conn.execute("SELECT * FROM budget_snapshots ORDER BY id DESC LIMIT ?",
                                (min(max(limit,1),100),))
        else:
            rows = conn.execute("SELECT * FROM budget_snapshots WHERE profile_id=? ORDER BY id DESC LIMIT ?",
                                (profile_id, min(max(limit,1),100)))
        for row in rows:
            item=dict(row)
            try:
                item["payload"] = json.loads(item["payload"])
            except (TypeError, json.JSONDecodeError):
                item["payload"] = {}
            result.append(item)
        return result


def has_budget_history(profile_id):
    with sqlite3.connect(DB, timeout=10) as conn:
        return conn.execute("SELECT 1 FROM budget_snapshots WHERE profile_id=? LIMIT 1",
                             (profile_id,)).fetchone() is not None


def record_decision(profile_id, operation, allowed, mode, reason):
    with sqlite3.connect(DB, timeout=10) as conn:
        conn.execute("INSERT INTO budget_decisions(profile_id,operation,allowed,mode,reason) VALUES (?,?,?,?,?)",
                     (profile_id,operation,int(allowed),mode,reason))
        conn.execute("DELETE FROM budget_decisions WHERE id NOT IN (SELECT id FROM budget_decisions ORDER BY id DESC LIMIT 2000)")


def recent_decisions(limit=20, profile_id=None):
    with sqlite3.connect(DB, timeout=10) as conn:
        conn.row_factory=sqlite3.Row
        if profile_id:
            rows = conn.execute("SELECT * FROM budget_decisions WHERE profile_id=? ORDER BY id DESC LIMIT ?",
                                (profile_id, min(max(limit,1),100)))
        else:
            rows = conn.execute("SELECT * FROM budget_decisions ORDER BY id DESC LIMIT ?",
                                (min(max(limit,1),100),))
        return [dict(row) for row in rows]
