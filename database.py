import os, sqlite3

DB = os.path.join(os.path.dirname(__file__), "data", "meetmind.db")

SCHEMA = """
CREATE TABLE employees(id INTEGER PRIMARY KEY, name TEXT UNIQUE, role TEXT, team TEXT);
CREATE TABLE meetings(id INTEGER PRIMARY KEY, title TEXT, date TEXT, status TEXT, notes TEXT);
CREATE TABLE attendees(meeting_id INT REFERENCES meetings, employee_id INT REFERENCES employees, PRIMARY KEY(meeting_id,employee_id));
CREATE TABLE decisions(id INTEGER PRIMARY KEY, meeting_id INT REFERENCES meetings, text TEXT);
CREATE TABLE commitments(id INTEGER PRIMARY KEY, meeting_id INT REFERENCES meetings, owner_id INT REFERENCES employees,
 task TEXT, due TEXT, original_due TEXT, status TEXT, depends_on INT REFERENCES commitments);
CREATE TABLE deadline_changes(id INTEGER PRIMARY KEY, commitment_id INT REFERENCES commitments, meeting_id INT REFERENCES meetings,
 old_due TEXT, new_due TEXT, reason TEXT);
CREATE TABLE documents(id INTEGER PRIMARY KEY, meeting_id INT REFERENCES meetings, filename TEXT, content TEXT, uploaded TEXT);
"""

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db():
    if os.path.exists(DB):
        return
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    from data.sample_data import SEED
    c = connect()
    c.executescript(SCHEMA)
    for table, rows in SEED.items():
        marks = ",".join("?" * len(rows[0]))
        c.executemany(f"INSERT INTO {table} VALUES({marks})", rows)
    c.commit()
    c.close()
