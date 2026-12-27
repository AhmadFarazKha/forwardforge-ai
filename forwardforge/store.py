"""Durable SQLite checkpoint store: runs, tasks, audit events. Resume after crash."""
import sqlite3, json, time, uuid, pathlib, threading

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
        """); self.db.commit()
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
    def message(self, rid, sender, recipient, kind, body):
        """Inter-agent message bus: agents hand off / report via shared log."""
        with self._lock:
            self.db.execute("INSERT INTO messages(run_id,ts,sender,recipient,kind,body) VALUES(?,?,?,?,?,?)",
                            (rid,time.time(),sender,recipient,kind,str(body)[:1000]))
            self.db.commit()
    def messages(self, rid):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM messages WHERE run_id=? ORDER BY id",(rid,))]
    def latest_run(self):
        r = self.db.execute("SELECT * FROM runs ORDER BY created DESC LIMIT 1").fetchone()
        return dict(r) if r else None
    def recent_runs(self, limit=8):
        """Recent task history for the web UI (rerun in one click)."""
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM runs ORDER BY created DESC LIMIT ?", (int(limit),))]
