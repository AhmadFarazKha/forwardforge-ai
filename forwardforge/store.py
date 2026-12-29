"""Durable SQLite checkpoint store: runs, tasks, audit events. Resume after crash.

Inter-agent messages (v1.9.0) are signed, taint-labelled envelopes chained
per run — see message_bus.py (ASI07 / MASIF prompt-infection fix).
"""
import sqlite3, json, time, uuid, pathlib, threading, secrets
from .message_bus import (GENESIS, agent_view, classify_taint,
                          integrity_report, load_or_create_key,
                          sign_envelope, verify_envelope)

class Store:
    def __init__(self, path):
        self.path = str(path); pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, task TEXT, status TEXT, created REAL, workspace TEXT);
        CREATE TABLE IF NOT EXISTS tasks(run_id TEXT, id TEXT, title TEXT, agent TEXT, kind TEXT,
            depends_on TEXT, risk TEXT, status TEXT, output TEXT, PRIMARY KEY(run_id,id));
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, ts REAL, kind TEXT, detail TEXT);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, ts REAL,
            sender TEXT, recipient TEXT, kind TEXT, body TEXT);
        """)
        # v1.9.0 migration: signed/taint-labelled message envelopes.
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(messages)")}
        for col, ddl in (("taint", "TEXT"), ("provenance", "TEXT"),
                         ("nonce", "TEXT"), ("prev_hash", "TEXT"),
                         ("signature", "TEXT")):
            if col not in cols:
                self.db.execute(f"ALTER TABLE messages ADD COLUMN {col} {ddl}")
        self.db.commit()
        self._msg_key = load_or_create_key(self.path)
    def create_run(self, task, workspace, nodes):
        with self._lock: return self._create_run(task, workspace, nodes)
    def _create_run(self, task, workspace, nodes):
        rid = uuid.uuid4().hex[:10]
        self.db.execute("INSERT INTO runs VALUES(?,?,?,?,?)",(rid,task,"running",time.time(),str(workspace)))
        for n in nodes:
            self.db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?)",
                (rid,n.id,n.title,n.agent,n.kind,json.dumps(n.depends_on),n.risk,"pending",""))
        self.db.commit(); self.event(rid,"run_created",task); return rid
    def event(self, rid, kind, detail=""):
        with self._lock: return self._event(rid, kind, detail)
    def _event(self, rid, kind, detail=""):
        self.db.execute("INSERT INTO events(run_id,ts,kind,detail) VALUES(?,?,?,?)",(rid,time.time(),kind,str(detail)[:500]))
        self.db.commit()
    def set_task(self, rid, tid, status, output=""):
        with self._lock: return self._set_task(rid, tid, status, output)
    def _set_task(self, rid, tid, status, output=""):
        self.db.execute("UPDATE tasks SET status=?,output=? WHERE run_id=? AND id=?",(status,output,rid,tid)); self.db.commit()
        self.event(rid,f"task_{status}",tid)
    def set_run(self, rid, status):
        with self._lock: return self._set_run(rid, status)
    def _set_run(self, rid, status):
        self.db.execute("UPDATE runs SET status=? WHERE id=?",(status,rid)); self.db.commit(); self.event(rid,f"run_{status}","")
    def tasks(self, rid):
        return [dict(r) for r in self.db.execute("SELECT * FROM tasks WHERE run_id=? ORDER BY rowid",(rid,))]
    def run(self, rid):
        r = self.db.execute("SELECT * FROM runs WHERE id=?",(rid,)).fetchone()
        return dict(r) if r else None
    def events(self, rid):
        return [dict(r) for r in self.db.execute("SELECT * FROM events WHERE run_id=? ORDER BY id",(rid,))]
    def message(self, rid, sender, recipient, kind, body, source=None,
                taint=None, parent_taint=None, provenance=None):
        """Signed, taint-labelled inter-agent envelope (v1.9.0).

        source in web/tool/skill/external/... forces taint=untrusted;
        forwarding passes parent_taint so labels never wash off.
        """
        with self._lock:
            ts = time.time(); body = str(body)[:1000]
            label = classify_taint(source=source, taint=taint,
                                   parent_taint=parent_taint)
            prov = provenance or source or sender
            prev = self.db.execute(
                "SELECT signature FROM messages WHERE run_id=? "
                "ORDER BY id DESC LIMIT 1", (rid,)).fetchone()
            prev_hash = (prev[0] if prev and prev[0] else GENESIS)
            nonce = secrets.token_hex(8)
            sig = sign_envelope(self._msg_key, run_id=rid, ts=ts,
                                sender=sender, recipient=recipient,
                                kind=kind, body=body, taint=label,
                                provenance=prov, nonce=nonce,
                                prev_hash=prev_hash)
            cur = self.db.execute(
                "INSERT INTO messages(run_id,ts,sender,recipient,kind,body,"
                "taint,provenance,nonce,prev_hash,signature) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (rid, ts, sender, recipient, kind, body, label, prov,
                 nonce, prev_hash, sig))
            self.db.commit()
            return cur.lastrowid
    def messages(self, rid):
        rows = [dict(r) for r in self.db.execute(
            "SELECT * FROM messages WHERE run_id=? ORDER BY id", (rid,))]
        prev_hash = GENESIS
        for r in rows:
            r["verified"] = bool(
                verify_envelope(self._msg_key, r)
                and (r.get("prev_hash") or GENESIS) == prev_hash)
            if r.get("signature"):
                prev_hash = r["signature"]
        return rows
    def agent_messages(self, rid):
        """Agent-facing view: untrusted bodies as opaque references."""
        return agent_view(self.messages(rid))
    def message_integrity(self, rid):
        return integrity_report(self.messages(rid))
    def cancel_queued(self, agent=None, run_id=None):
        """Kill-switch layer 5 (work in flight): pending/awaiting tasks
        are cancelled so they cannot fire after the stop; done work and
        the audit record are preserved. Returns tasks cancelled."""
        with self._lock:
            q = ("UPDATE tasks SET status='cancelled',"
                 "output='cancelled by kill-switch' WHERE status IN"
                 " ('pending','awaiting_approval')")
            args = []
            if agent: q += " AND agent=?"; args.append(agent)
            if run_id: q += " AND run_id=?"; args.append(run_id)
            cur = self.db.execute(q, args); self.db.commit()
            n = cur.rowcount
            for r in self.db.execute(
                    "SELECT DISTINCT run_id FROM tasks WHERE"
                    " status='cancelled'"):
                self.event(r[0], "killswitch_cancelled",
                           f"agent={agent or '*'} tasks={n}")
            return n
    def latest_run(self):
        r = self.db.execute("SELECT * FROM runs ORDER BY created DESC LIMIT 1").fetchone()
        return dict(r) if r else None
    def recent_runs(self, limit=8):
        """Recent task history for the web UI (rerun in one click)."""
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM runs ORDER BY created DESC LIMIT ?", (int(limit),))]
