import sqlite3


def add_member(name, tags=None):
    if tags is None:
        tags = []
    tags.append("new")
    return {"name": name, "tags": tags}


def find_member(db_path, name):
    conn = sqlite3.connect(db_path)
    query = "SELECT * FROM members WHERE name = ?"
    rows = conn.execute(query, (name,)).fetchall()
    return rows


def average_score(scores):
    if not scores:
        return 0
    total = sum(scores)
    return total / len(scores)
