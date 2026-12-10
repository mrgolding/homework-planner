"""Homework Planner - a small Flask web app.

Run:  pip install -r requirements.txt
      flask --app app run --debug
"""
import os
import sqlite3
from datetime import date
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

SUBJECTS = ["Maths", "English", "Science", "Computer Science", "History", "Languages", "Other"]
PRIORITIES = {1: "High", 2: "Medium", 3: "Low"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id  INTEGER NOT NULL REFERENCES users(id),
    title    TEXT    NOT NULL,
    subject  TEXT    NOT NULL,
    due_date TEXT    NOT NULL,
    priority INTEGER NOT NULL CHECK (priority BETWEEN 1 AND 3),
    done     INTEGER NOT NULL DEFAULT 0
);
"""


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-change-me"),
        DATABASE=os.path.join(app.instance_path, "planner.db"),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    # ---------- database helpers ----------
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with app.app_context():
        get_db().executescript(SCHEMA)

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    def get_own_task(task_id):
        """Fetch a task, but only if it belongs to the logged-in user."""
        task = get_db().execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, session["user_id"])
        ).fetchone()
        if task is None:
            abort(404)
        return task

    def validate_task(form):
        """Return (values, error). Values are cleaned and ready to store."""
        title = form.get("title", "").strip()
        subject = form.get("subject", "")
        due = form.get("due_date", "")
        if not title or len(title) > 100:
            return None, "Title must be 1-100 characters."
        if subject not in SUBJECTS:
            return None, "Choose a subject from the list."
        try:
            date.fromisoformat(due)
        except ValueError:
            return None, "Enter a valid due date."
        try:
            priority = int(form.get("priority", ""))
        except ValueError:
            priority = 0
        if priority not in PRIORITIES:
            return None, "Choose a priority."
        return (title, subject, due, priority), None

    # ---------- accounts ----------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not (3 <= len(username) <= 20) or not username.isalnum():
                flash("Username must be 3-20 letters or numbers.")
            elif len(password) < 8:
                flash("Password must be at least 8 characters.")
            else:
                try:
                    db = get_db()
                    db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                               (username, generate_password_hash(password)))
                    db.commit()
                except sqlite3.IntegrityError:
                    flash("That username is taken.")
                else:
                    flash("Account created. Please log in.")
                    return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = get_db().execute("SELECT * FROM users WHERE username = ?",
                                    (request.form.get("username", "").strip(),)).fetchone()
            if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
                session.clear()
                session["user_id"], session["username"] = user["id"], user["username"]
                return redirect(url_for("index"))
            flash("Wrong username or password.")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    # ---------- tasks ----------
    @app.route("/")
    @login_required
    def index():
        subject = request.args.get("subject", "")
        sql = "SELECT * FROM tasks WHERE user_id = ?"
        params = [session["user_id"]]
        if subject in SUBJECTS:
            sql += " AND subject = ?"
            params.append(subject)
        # unfinished first, then soonest due date, then highest priority
        tasks = get_db().execute(sql + " ORDER BY done, due_date, priority", params).fetchall()
        return render_template("index.html", tasks=tasks, subjects=SUBJECTS, priorities=PRIORITIES,
                               current=subject, today=date.today().isoformat())

    @app.route("/add", methods=["POST"])
    @login_required
    def add():
        values, error = validate_task(request.form)
        if error:
            flash(error)
        else:
            db = get_db()
            db.execute("INSERT INTO tasks (user_id, title, subject, due_date, priority) VALUES (?, ?, ?, ?, ?)",
                       (session["user_id"], *values))
            db.commit()
        return redirect(url_for("index"))

    @app.route("/edit/<int:task_id>", methods=["GET", "POST"])
    @login_required
    def edit(task_id):
        task = get_own_task(task_id)
        if request.method == "POST":
            values, error = validate_task(request.form)
            if error:
                flash(error)
            else:
                db = get_db()
                db.execute("UPDATE tasks SET title = ?, subject = ?, due_date = ?, priority = ? WHERE id = ?",
                           (*values, task_id))
                db.commit()
                return redirect(url_for("index"))
        return render_template("edit.html", task=task, subjects=SUBJECTS, priorities=PRIORITIES)

    @app.route("/toggle/<int:task_id>", methods=["POST"])
    @login_required
    def toggle(task_id):
        task = get_own_task(task_id)
        db = get_db()
        db.execute("UPDATE tasks SET done = ? WHERE id = ?", (0 if task["done"] else 1, task_id))
        db.commit()
        return redirect(url_for("index"))

    @app.route("/delete/<int:task_id>", methods=["POST"])
    @login_required
    def delete(task_id):
        get_own_task(task_id)
        db = get_db()
        db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        db.commit()
        return redirect(url_for("index"))

    return app


app = create_app()
