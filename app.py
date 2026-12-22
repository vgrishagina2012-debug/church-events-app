import sqlite3
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
DB_NAME = "church_events.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT NOT NULL,
                location TEXT NOT NULL,
                responsible TEXT NOT NULL,
                status TEXT DEFAULT 'Запланировано'
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                task_name TEXT NOT NULL,
                assignee TEXT NOT NULL,
                is_done INTEGER DEFAULT 0,
                FOREIGN KEY (event_id) REFERENCES events (id) ON DELETE CASCADE
            );
        """)

        count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        if count == 0:
            conn.execute("""
                INSERT INTO events (title, event_type, event_date, event_time, location, responsible, status)
                VALUES 
                ('Воскресная Божественная литургия', 'Богослужение', '2026-12-27', '09:00', 'Главный храм', 'Иерей Алексий', 'Подготовка'),
                ('Рождественский приходской праздник', 'Праздник', '2027-01-07', '12:00', 'Воскресная школа', 'Мария Иванова', 'Запланировано'),
                ('Сбор гуманитарной помощи', 'Социальное служение', '2026-12-29', '15:00', 'Трапезная', 'Дмитрий Соколов', 'Запланировано')
            """)
            conn.execute("""
                INSERT INTO tasks (event_id, task_name, assignee, is_done)
                VALUES 
                (1, 'Подготовка алтаря и облачений', 'Пономарь Иван', 1),
                (1, 'Свечной ящик и записки', 'Елена Петрова', 0),
                (2, 'Украшение зала и ёлки', 'Молодежный клуб', 0)
            """)


@app.route("/")
def index():
    event_type = request.args.get("type", "")
    with get_db() as conn:
        if event_type:
            events = conn.execute(
                "SELECT * FROM events WHERE event_type = ? ORDER BY event_date, event_time",
                (event_type,),
            ).fetchall()
        else:
            events = conn.execute(
                "SELECT * FROM events ORDER BY event_date, event_time"
            ).fetchall()

        tasks = conn.execute("""
            SELECT tasks.*, events.title AS event_title 
            FROM tasks 
            JOIN events ON tasks.event_id = events.id
            ORDER BY tasks.is_done ASC, tasks.id DESC
        """).fetchall()

    return render_template("index.html", events=events, tasks=tasks, selected_type=event_type)


@app.route("/add_event", methods=["POST"])
def add_event():
    title = request.form["title"].strip()
    event_type = request.form["event_type"]
    event_date = request.form["event_date"]
    event_time = request.form["event_time"]
    location = request.form["location"].strip()
    responsible = request.form["responsible"].strip()

    if title and event_date and location:
        with get_db() as conn:
            conn.execute(
                """INSERT INTO events (title, event_type, event_date, event_time, location, responsible)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (title, event_type, event_date, event_time, location, responsible),
            )
    return redirect(url_for("index"))


@app.route("/update_status/<int:event_id>", methods=["POST"])
def update_status(event_id):
    new_status = request.form["status"]
    with get_db() as conn:
        conn.execute("UPDATE events SET status = ? WHERE id = ?", (new_status, event_id))
    return redirect(url_for("index"))


@app.route("/delete_event/<int:event_id>", methods=["POST"])
def delete_event(event_id):
    with get_db() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    return redirect(url_for("index"))


@app.route("/add_task", methods=["POST"])
def add_task():
    event_id = request.form["event_id"]
    task_name = request.form["task_name"].strip()
    assignee = request.form["assignee"].strip()

    if event_id and task_name and assignee:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO tasks (event_id, task_name, assignee) VALUES (?, ?, ?)",
                (event_id, task_name, assignee),
            )
    return redirect(url_for("index"))


@app.route("/toggle_task/<int:task_id>", methods=["POST"])
def toggle_task(task_id):
    with get_db() as conn:
        conn.execute("UPDATE tasks SET is_done = 1 - is_done WHERE id = ?", (task_id,))
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
