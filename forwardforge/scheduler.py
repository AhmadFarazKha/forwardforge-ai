"""Local scheduler + priority queue (SQLite): cron-like recurring tasks,
shuffled minutes, clean-block sequencing (never interleave a series)."""
import json, random, sqlite3, time

class Scheduler:
    def __init__(self, db_path):
        self.db = sqlite3.connect(str(db_path)); self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS schedules(
            id INTEGER PRIMARY KEY, task TEXT, series TEXT, part INTEGER,
            every_minutes INTEGER, next_run REAL, priority INTEGER DEFAULT 5,
            enabled INTEGER DEFAULT 1)""")
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(schedules)")}
        if "agent" not in cols:  # v1.12.0: trigger owner for kill-switch
            self.db.execute("ALTER TABLE schedules ADD COLUMN agent TEXT DEFAULT ''")
        self.db.commit()
    def add(self, task, every_minutes=1440, series="", part=1, priority=5,
            shuffle_minutes=17, rng=None, now=None, agent=""):
        rng = rng or random; now = now if now is not None else time.time()
        jitter = rng.randint(0, max(0, shuffle_minutes)) * 60
        cur = self.db.execute(
            "INSERT INTO schedules(task,series,part,every_minutes,next_run,priority,agent)"
            " VALUES(?,?,?,?,?,?,?)",
            (task, series, part, every_minutes, now + every_minutes*60 + jitter, priority, agent))
        self.db.commit(); return cur.lastrowid
    def due(self, now=None):
        now = now if now is not None else time.time()
        rows = self.db.execute(
            "SELECT * FROM schedules WHERE enabled=1 AND next_run<=? "
            "ORDER BY series, part, priority DESC, next_run", (now,)).fetchall()
        # Clean-block rule: within a series, only the lowest unfinished part runs.
        seen, out = set(), []
        for r in rows:
            if r["series"] and r["series"] in seen: continue
            if r["series"]: seen.add(r["series"])
            out.append(dict(r))
        return out
    def mark_ran(self, sid, now=None, rng=None):
        now = now if now is not None else time.time(); rng = rng or random
        row = self.db.execute("SELECT every_minutes FROM schedules WHERE id=?", (sid,)).fetchone()
        nxt = now + row["every_minutes"]*60 + rng.randint(0, 17)*60
        self.db.execute("UPDATE schedules SET next_run=? WHERE id=?", (nxt, sid)); self.db.commit()
        return nxt
    def disable_for_agent(self, agent):
        """Kill-switch layer 2 (triggers): a stopped agent must not wake
        up again at the top of the hour. Returns rows disabled."""
        cur = self.db.execute(
            "UPDATE schedules SET enabled=0 WHERE agent=? AND enabled=1",
            (agent,)); self.db.commit(); return cur.rowcount
    def disable_all(self):
        cur = self.db.execute(
            "UPDATE schedules SET enabled=0 WHERE enabled=1")
        self.db.commit(); return cur.rowcount
    def list(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM schedules ORDER BY id")]
