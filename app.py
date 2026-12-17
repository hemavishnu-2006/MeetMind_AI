import io, re
from datetime import date
from flask import Flask, abort, jsonify, render_template, request
import ai
from database import connect, init_db

ai.load_env()
init_db()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
PAGES = {"dashboard": "Dashboard", "memory": "Memory Vault", "commitments": "Commitments",
         "insights": "Context Insights", "brief": "Meeting Brief"}
STATUSES = ("Pending", "In Progress", "Done")

def q(sql, args=()):
    c = connect()
    try:
        rows = [dict(r) for r in c.execute(sql, args)]
        c.commit()
        return rows
    finally:
        c.close()

def commitments():
    rows = q("""SELECT c.*, e.name owner, m.title meeting FROM commitments c
        JOIN employees e ON e.id=c.owner_id JOIN meetings m ON m.id=c.meeting_id ORDER BY c.due""")
    today = date.today().isoformat()
    for r in rows:
        r["overdue"] = r["status"] != "Done" and r["due"] < today
        r["slips"] = q("SELECT * FROM deadline_changes WHERE commitment_id=? ORDER BY id", (r["id"],))
    return rows

def gaps():
    items = commitments()
    by_id = {c["id"]: c for c in items}
    out = []
    def add(level, title, detail, c):
        out.append({"level": level, "title": title, "detail": detail, "commitment_id": c["id"], "owner": c["owner"]})
    for c in items:
        if c["status"] == "Done":
            continue
        if c["overdue"]:
            add("High", "Overdue commitment", f"{c['owner']}: '{c['task']}' was due {c['due']}.", c)
        dep = by_id.get(c["depends_on"])
        if not dep or dep["status"] == "Done":
            continue
        if dep["due"] >= c["due"]:
            add("High", "Dependency conflict", f"'{c['task']}' (due {c['due']}) needs '{dep['task']}', due {dep['due']}.", c)
        for s in dep["slips"][-1:]:
            if not q("SELECT 1 x FROM attendees WHERE meeting_id=? AND employee_id=?", (s["meeting_id"], c["owner_id"])):
                add("Medium", "Owner missed a deadline change",
                    f"{c['owner']} was not in the meeting that moved '{dep['task']}' to {s['new_due']} ({s['reason']}).", c)
    return out

def context():
    lines = []
    for m in q("SELECT * FROM meetings ORDER BY date"):
        lines.append(f"Meeting {m['date']} {m['title']} ({m['status']}): {m['notes']}")
    lines += [f"Decision ({d['date']}): {d['text']}" for d in
              q("SELECT d.text,m.date FROM decisions d JOIN meetings m ON m.id=d.meeting_id")]
    lines += [f"Commitment: {c['owner']} - {c['task']} - due {c['due']} (first {c['original_due']}) - {c['status']}"
              for c in commitments()]
    lines += [f"Document {d['filename']}: {d['content'][:3000]}" for d in q("SELECT * FROM documents")]
    return "\n".join(lines)

def search(term):
    words = [w for w in re.findall(r"\w+", term.lower()) if len(w) > 2 and w not in
             ("the", "and", "was", "what", "who", "why", "when", "how", "did", "for", "are")]
    records = [("Meeting", m["title"], m["date"] + ". " + m["notes"]) for m in q("SELECT * FROM meetings")]
    records += [("Decision", d["title"], d["text"]) for d in
                q("SELECT d.text,m.title FROM decisions d JOIN meetings m ON m.id=d.meeting_id")]
    records += [("Commitment", c["owner"], f"{c['task']}. Due {c['due']}. {c['status']}. " +
                 " ".join(s["reason"] for s in c["slips"])) for c in commitments()]
    records += [("Document", d["filename"], d["content"]) for d in q("SELECT * FROM documents")]
    scored = []
    for kind, title, text in records:
        hay = f"{title} {text}".lower()
        score = sum(w in hay for w in words)
        if score or not term.strip():
            scored.append((score, {"kind": kind, "title": title, "text": text[:400]}))
    return [r for _, r in sorted(scored, key=lambda x: -x[0])][:20]

@app.route("/")
@app.route("/<page>")
def page(page="dashboard"):
    if page not in PAGES:
        abort(404)
    return render_template(page + ".html", page=page, pages=PAGES, ai_on=ai.enabled())

@app.get("/api/dashboard")
def dashboard():
    items = commitments()
    done = sum(c["status"] == "Done" for c in items)
    meetings = q("SELECT * FROM meetings ORDER BY date")
    for m in meetings:
        m["commitments"] = [c for c in items if c["meeting_id"] == m["id"]]
    return jsonify(meetings=meetings, total=len(items), done=done, overdue=sum(c["overdue"] for c in items),
                   moved=sum(bool(c["slips"]) for c in items), gaps=gaps()[:4],
                   health=round(100 * done / len(items)) if items else 0)

@app.get("/api/meta")
def meta():
    return jsonify(employees=q("SELECT * FROM employees"), meetings=q("SELECT id,title,date,status FROM meetings ORDER BY date"),
                   documents=q("SELECT id,filename,uploaded,meeting_id FROM documents ORDER BY id DESC"))

@app.get("/api/search")
def api_search():
    return jsonify(search(request.args.get("q", "")))

@app.post("/api/ask")
def api_ask():
    question = str((request.get_json(silent=True) or {}).get("question", "")).strip()
    if not question:
        return jsonify(error="Type a question first."), 400
    hits = search(question)[:5]
    fallback = "\n".join(f"- [{h['kind']}: {h['title']}] {h['text']}" for h in hits) or "No matching records."
    text, mode = ai.ask(question, context(), "Closest records:\n" + fallback)
    return jsonify(answer=text, mode=mode)

def extract(name, data):
    ext = name.rsplit(".", 1)[-1].lower()
    if ext == "txt":
        return data.decode("utf-8", errors="replace")
    if ext == "pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
    if ext == "docx":
        from docx import Document
        d = Document(io.BytesIO(data))
        cells = [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows]
        return "\n".join([p.text for p in d.paragraphs] + cells)
    raise ValueError("Only PDF, DOCX and TXT files are supported.")

@app.post("/api/upload")
def upload():
    f = request.files.get("file")
    mid = request.form.get("meeting_id", type=int)
    if not f or not f.filename:
        return jsonify(error="Choose a file."), 400
    if not q("SELECT 1 x FROM meetings WHERE id=?", (mid,)):
        return jsonify(error="Choose a meeting."), 400
    try:
        text = extract(f.filename, f.read()).strip()
    except Exception as e:
        return jsonify(error=f"Could not read the file: {e}"), 400
    if not text:
        return jsonify(error="No text found. Scanned PDFs are not supported."), 400
    q("INSERT INTO documents(meeting_id,filename,content,uploaded) VALUES(?,?,?,?)",
      (mid, f.filename, text, date.today().isoformat()))
    added = 0
    # Lines like "ACTION: Name | task | YYYY-MM-DD" become tracked commitments
    for name, task, due in re.findall(r"^\s*ACTION:\s*([^|\n]+)\|([^|\n]+)\|\s*(\d{4}-\d\d-\d\d)", text, re.M):
        owner = q("SELECT id FROM employees WHERE lower(name)=lower(?)", (name.strip(),))
        if owner and valid_date(due) and not q("SELECT 1 x FROM commitments WHERE task=? AND owner_id=?", (task.strip(), owner[0]["id"])):
            insert(mid, owner[0]["id"], task.strip(), due, None)
            added += 1
    return jsonify(message=f"Saved {f.filename}. {added} commitment(s) added.")

def valid_date(s):
    try:
        date.fromisoformat(s)
        return len(s) == 10
    except (TypeError, ValueError):
        return False

def insert(mid, owner, task, due, dep):
    q("INSERT INTO commitments(meeting_id,owner_id,task,due,original_due,status,depends_on) VALUES(?,?,?,?,?,'Pending',?)",
      (mid, owner, task, due, due, dep))

@app.get("/api/commitments")
def api_commitments():
    return jsonify(commitments())

@app.post("/api/commitments")
def add_commitment():
    d = request.get_json(silent=True) or {}
    task = str(d.get("task", "")).strip()
    if not task or not valid_date(d.get("due")):
        return jsonify(error="Task and due date are required."), 400
    try:
        insert(int(d["meeting_id"]), int(d["owner_id"]), task, d["due"], int(d["depends_on"]) if d.get("depends_on") else None)
    except Exception:
        return jsonify(error="Invalid meeting, owner or dependency."), 400
    return jsonify(message="Commitment added.")

@app.patch("/api/commitments/<int:cid>")
def update_commitment(cid):
    d = request.get_json(silent=True) or {}
    rows = q("SELECT * FROM commitments WHERE id=?", (cid,))
    if not rows:
        return jsonify(error="Commitment not found."), 404
    if "status" in d:
        if d["status"] not in STATUSES:
            return jsonify(error="Invalid status."), 400
        q("UPDATE commitments SET status=? WHERE id=?", (d["status"], cid))
    if "due" in d:
        reason = str(d.get("reason", "")).strip()
        if not valid_date(d["due"]) or not reason:
            return jsonify(error="A new date and a reason are required."), 400
        last = q("SELECT id FROM meetings WHERE status='Completed' ORDER BY date DESC LIMIT 1")[0]["id"]
        q("INSERT INTO deadline_changes(commitment_id,meeting_id,old_due,new_due,reason) VALUES(?,?,?,?,?)",
          (cid, last, rows[0]["due"], d["due"], reason))
        q("UPDATE commitments SET due=? WHERE id=?", (d["due"], cid))
    return jsonify(message="Updated.")

@app.get("/api/insights")
def insights():
    return jsonify(gaps())

@app.get("/api/brief/<int:mid>")
def brief(mid):
    m = q("SELECT * FROM meetings WHERE id=?", (mid,))
    if not m:
        return jsonify(error="Meeting not found."), 404
    m = m[0]
    people = q("SELECT e.* FROM employees e JOIN attendees a ON a.employee_id=e.id WHERE a.meeting_id=?", (mid,))
    ids = {p["id"] for p in people}
    open_items = [c for c in commitments() if c["status"] != "Done" and c["owner_id"] in ids]
    risks = [g for g in gaps() if g["commitment_id"] in {c["id"] for c in open_items}]
    decisions = q("""SELECT d.text,m.title,m.date FROM decisions d JOIN meetings m ON m.id=d.meeting_id
        WHERE m.date<=? ORDER BY m.date DESC LIMIT 5""", (m["date"],))
    agenda = [f"Resolve: {g['title']} ({g['owner']})" for g in risks[:4]] + \
             [f"Status: {c['task']} ({c['owner']}, due {c['due']})" for c in open_items[:4]]
    return jsonify(meeting=m, attendees=people, pending=open_items, risks=risks, decisions=decisions, agenda=agenda)

@app.post("/api/brief/<int:mid>/summary")
def summary(mid):
    res = brief(mid)
    if isinstance(res, tuple):
        return res
    b = res.get_json()
    fallback = (f"{b['meeting']['title']}: {len(b['pending'])} open commitment(s) and {len(b['risks'])} context gap(s).\n"
                + "\n".join("- " + g["detail"] for g in b["risks"]))
    text, mode = ai.ask(f"Write a short pre-meeting brief for '{b['meeting']['title']}' on {b['meeting']['date']}.",
                        context(), fallback)
    return jsonify(answer=text, mode=mode)

@app.errorhandler(413)
def too_big(_):
    return jsonify(error="File is larger than 5 MB."), 413

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
