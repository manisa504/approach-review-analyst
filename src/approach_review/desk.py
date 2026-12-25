"""Local review page. An analyst approves, edits or rejects each draft, and only then is a record stored.

Run "python -m approach_review.desk" and open http://127.0.0.1:8765. The page is not reachable from other computers.
"""
import copy
import json
import re
import sqlite3
import threading
from collections import Counter
from contextlib import nullcontext
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from approach_review import checker, evidence
from approach_review.audit import ROOT, VARIABLES

STORE = ROOT / "data" / "reviews" / "reviews.sqlite"
PAGE = Path(__file__).with_name("desk.html")
QUESTIONS = ["fair_reading", "explains_flag", "fair_reports", "no_blame", "numbers"]
SHOWN = ["airspeed", "glideslope", "flap_position"]
COLUMNS = ["approach_id", "decision", "original", "final", "reviewer", "time", "reason", "warnings", "grades"]
PACKED = {"original", "final", "warnings", "grades"}
TABLES = """
CREATE TABLE IF NOT EXISTS cases (approach_id INTEGER PRIMARY KEY, unusual REAL NOT NULL, to_grade INTEGER NOT NULL,
    review TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions (approach_id INTEGER PRIMARY KEY REFERENCES cases,
    decision TEXT NOT NULL CHECK (decision IN ('approve', 'edit', 'reject')),
    original TEXT NOT NULL, final TEXT NOT NULL, reviewer TEXT NOT NULL CHECK (trim(reviewer) != ''), time TEXT NOT NULL,
    reason TEXT NOT NULL, warnings TEXT NOT NULL, grades TEXT NOT NULL);
"""


def rewrite(draft, texts):
    """Put the analyst's text in the draft, and drop numbers that the text no longer has."""
    final = copy.deepcopy(draft)
    if not isinstance(texts, list) or len(texts) != len(final["claims"]) or not all(isinstance(t, str) for t in texts):
        raise ValueError("An edit needs one text for each claim.")
    for claim, text in zip(final["claims"], texts):
        claim["text"], left, kept = text.strip(), Counter(map(checker.clean, checker.NUMBER.findall(text))), []
        for n in claim["numbers"]:
            if left[checker.clean(n["written"])] > 0:
                left[checker.clean(n["written"])] -= 1
                kept.append(n)
        claim["numbers"] = kept
    final["claims"] = [c for c in final["claims"] if c["text"]]
    if not final["claims"]:
        raise ValueError("An edit cannot remove every claim. Reject the draft instead.")
    return final


class Store:
    def __init__(self, path=STORE):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db, self.lock = sqlite3.connect(path, check_same_thread=False), threading.Lock()
        self.db.row_factory = sqlite3.Row
        self.db.executescript(TABLES)

    def add(self, review, to_grade=False):
        """Add a review to the queue. A review that is already there stays as it is."""
        with self.lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?, ?, ?)", (
                review["approach_id"], 1 - review["detector"]["probabilities"]["nominal"], int(to_grade), json.dumps(review)))

    def queue(self):
        with self.lock:
            rows = self.db.execute("SELECT c.*, d.decision FROM cases c LEFT JOIN decisions d USING (approach_id) "
                                   "ORDER BY unusual DESC, approach_id").fetchall()
        out = []
        for r in rows:
            review = json.loads(r["review"])
            out.append({"approach_id": r["approach_id"], "unusual": r["unusual"], "to_grade": bool(r["to_grade"]),
                        "class": review["detector"]["class"], "status": review["status"], "decision": r["decision"]})
        return out

    def case(self, approach_id):
        with self.lock:
            row = self.db.execute("SELECT * FROM cases WHERE approach_id = ?", (approach_id,)).fetchone()
        if row is None:
            raise ValueError("This approach is not in the queue.")
        return json.loads(row["review"]), bool(row["to_grade"])

    def decision(self, approach_id):
        with self.lock:
            row = self.db.execute("SELECT * FROM decisions WHERE approach_id = ?", (approach_id,)).fetchone()
        return row and {k: json.loads(row[k]) if k in PACKED else row[k] for k in row.keys()}

    def decide(self, approach_id, decision, reviewer, texts=None, grades=None, reason="", confirmed=False):
        """Check the final text again and store the decision. A mismatch needs a second confirmation."""
        review, to_grade = self.case(approach_id)
        reviewer, reason, grades = str(reviewer or "").strip(), str(reason or "").strip(), grades or {}
        if "draft" not in review:
            raise ValueError("This approach has no draft to decide on.")
        if self.decision(approach_id):
            raise ValueError("This approach already has a stored decision.")
        if decision not in ("approve", "edit", "reject"):
            raise ValueError("Choose approve, edit or reject.")
        if not reviewer:
            raise ValueError("Enter your name.")
        if (to_grade or grades) and (set(grades) != set(QUESTIONS) or not all(isinstance(g, bool) for g in grades.values())):
            raise ValueError("Answer all five questions.")
        if not reason and (decision != "approve" or not all(grades.values())):
            raise ValueError("Give a short reason for an edit, a rejection or a no.")
        final = rewrite(review["draft"], texts) if decision == "edit" else review["draft"]
        if decision == "edit" and final == review["draft"]:
            raise ValueError("The text is unchanged. Change it, or choose approve or reject.")
        found = {c for a in review["attempts"] for c in a["found"]}
        warnings = [] if decision == "reject" else checker.check(final, approach_id, found)
        if warnings and not confirmed:
            return {"saved": False, "warnings": warnings}
        self.write({"approach_id": approach_id, "decision": decision, "original": review["draft"], "final": final,
                    "reviewer": reviewer, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reason": reason,
                    "warnings": warnings, "grades": grades})
        return {"saved": True, "warnings": warnings}

    def write(self, record):
        row = [record[k] if k not in PACKED else json.dumps(record[k]) for k in COLUMNS]
        with self.lock, self.db:
            self.db.execute("INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", row)


def chart(approach_id, variable, seconds):
    x = evidence.window(approach_id)[:, VARIABLES.index(variable)]
    out = {"variable": variable, "unit": evidence.unit(variable), "values": [round(float(v), 4) for v in x], "cited": sorted(seconds)}
    if variable in evidence.COMPARED:
        n, j = evidence.sources()[2], evidence.COMPARED.index(variable)
        out |= {side: [round(float(v), 4) for v in n[side][:, j]] for side in ("low", "high")}
    return out


def facts(claim, approach_id):
    """What the sources hold for each number, next to what the draft says."""
    out = []
    for n in claim["numbers"]:
        true = "in the report text" if claim["kind"] == "report" else checker.source(n["citation"], n["field"], approach_id)
        out.append({"written": n["written"], "field": n["field"].replace("_", " "), "citation": n["citation"],
                    "recorded": round(true, 3) if isinstance(true, (int, float)) else true})
    return out


def page_case(store, approach_id):
    """Everything that the page shows. It leaves out NASA's label and any AI grade."""
    review, to_grade = store.case(approach_id)
    place = evidence.sources()[1].loc[approach_id]
    out = {"approach_id": approach_id, "status": review["status"], "reason": review.get("reason"), "to_grade": to_grade,
           "airport": place.arrival_airport, "runway": place.arrival_runway, "detector": review["detector"], "claims": []}
    cited = {v: set() for v in SHOWN}
    for c in review.get("draft", {}).get("claims", []):
        for citation in c["citations"]:
            if at := checker.parse(citation, approach_id):
                cited.setdefault(at[0], set()).update([] if at[1] is None else [at[1]])
        reports = [(c_, checker.report(c_)) for c_ in c["citations"] if c["kind"] == "report"]
        out["claims"].append({"kind": c["kind"], "text": c["text"], "facts": facts(c, approach_id), "reports": [
            {"citation": k, "date": r.date, "aircraft": r.aircraft, "synopsis": r.synopsis, "narrative": r.narrative}
            for k, r in reports if r is not None]})
    out["charts"] = [chart(approach_id, v, s_) for v, s_ in cited.items()]
    d = store.decision(approach_id)
    out["decision"] = d and {k: d[k] for k in ("decision", "reviewer", "time", "reason", "grades", "warnings", "final")}
    return out


def serve(store, port=8765, public=None, watch=lambda method, route: nullcontext({})):
    """Serve the page to this computer only, or behind Azure sign in when public holds the web address of the page."""
    class Handler(BaseHTTPRequestHandler):
        def send(self, body, kind="application/json", code=200):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.seen["code"] = code
            self.send_response(code)
            for k, v in {"Content-Type": f"{kind}; charset=utf-8", "Content-Length": len(body), "Cache-Control": "no-store",
                         "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"}.items():
                self.send_header(k, str(v))
            self.end_headers()
            self.wfile.write(body)

        def local(self):
            """Other websites open in the same browser must not read or save anything."""
            hosts = {public} if public else {f"{h}:{self.server.server_address[1]}" for h in ("127.0.0.1", "localhost")}
            host, origin = self.headers.get("Host"), self.headers.get("Origin")
            return host in hosts and origin in (None, f"{'https' if public else 'http'}://{host}")

        def user(self):
            """Azure sets this header after sign in and refuses it from outside. On this computer there is no sign in."""
            return self.headers.get("X-MS-CLIENT-PRINCIPAL-NAME", "").strip() if public else None

        def answer(self, run):
            route = re.sub(r"\d+", "{id}", self.path) if re.fullmatch(r"/|/api/(queue|me|decide|case/\d+)", self.path) else "other"
            with watch(self.command, route) as self.seen:
                if public and not self.user():
                    return self.send({"error": "Sign in first."}, code=401)
                run()

        def do_GET(self):
            self.answer(self.get)

        def do_POST(self):
            self.answer(self.post)

        def get(self):
            if not self.local():
                return self.send({"error": "Refused."}, code=403)
            if self.path == "/":
                return self.send(PAGE.read_bytes(), "text/html")
            if self.path == "/api/me":
                return self.send({"name": self.user()})
            if self.path == "/api/queue":
                return self.send(store.queue())
            if m := re.fullmatch(r"/api/case/(\d+)", self.path):
                try:
                    return self.send(page_case(store, int(m[1])))
                except ValueError as error:
                    return self.send({"error": str(error)}, code=404)
            self.send({"error": "Not found."}, code=404)

        def post(self):
            if not self.local() or self.headers.get("Content-Type") != "application/json" or self.path != "/api/decide":
                return self.send({"error": "Refused."}, code=403)
            try:
                size = int(self.headers.get("Content-Length", 0))
                if size > 100_000:
                    raise ValueError("The text is too long.")
                b = json.loads(self.rfile.read(size))
                self.send(store.decide(int(b["approach_id"]), b.get("decision"), self.user() or b.get("reviewer"), b.get("texts"),
                                       b.get("grades"), b.get("reason"), b.get("confirmed") is True))
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                self.send({"error": str(error)}, code=400)

        def log_message(self, *args):
            pass
    return ThreadingHTTPServer(("0.0.0.0" if public else "127.0.0.1", port), Handler)


if __name__ == "__main__":
    evidence.sources()
    site = serve(Store())
    print("Open http://127.0.0.1:8765 in your browser. Press Control and C here to stop.")
    try:
        site.serve_forever()
    except KeyboardInterrupt:
        pass
