"""Student Notes: a small Flask web app that stores notes in a MySQL database."""
import os
import sys
import time

import pymysql
from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

DB = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "notes"),
    "password": os.environ.get("DB_PASSWORD", "notes"),
    "database": os.environ.get("DB_NAME", "notesdb"),
}


def get_db():
    return pymysql.connect(**DB, autocommit=True, cursorclass=pymysql.cursors.DictCursor)


def init_db(retries=30):
    """Create the notes table, waiting for MySQL to accept connections."""
    for _ in range(retries):
        try:
            with get_db() as conn, conn.cursor() as cur:
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS notes ("
                    " id INT AUTO_INCREMENT PRIMARY KEY,"
                    " title VARCHAR(100) NOT NULL,"
                    " body TEXT NOT NULL,"
                    " created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
                )
            return
        except pymysql.err.OperationalError:
            time.sleep(2)
    raise RuntimeError("database not reachable")


@app.route("/")
def index():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, title, body, created_at FROM notes ORDER BY id DESC")
        notes = cur.fetchall()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()[:100]
    body = request.form.get("body", "").strip()
    if title and body:
        with get_db() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO notes (title, body) VALUES (%s, %s)", (title, body))
    return redirect(url_for("index"))


@app.route("/delete/<int:note_id>", methods=["POST"])
def delete(note_id):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    return redirect(url_for("index"))


@app.route("/health")
def health():
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT VERSION() AS v, COUNT(*) AS n FROM notes")
        row = cur.fetchone()
    return {"status": "ok", "database": "mysql " + row["v"], "notes": row["n"]}


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
