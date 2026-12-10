# Homework Planner

A web app where students log in, add homework with a subject, due date and priority, and see what is due next. Overdue work is highlighted.

> Exemplar project in the style of an IB Computer Science Internal Assessment / A-level NEA. Style: **Python Flask web app + SQLite, with user accounts**.

## Scenario

The client is a Grade 10 tutor. Her tutees keep missing deadlines because homework is spread across notebooks, emails and the LMS. She wants one simple planner each student can use on a phone or laptop, where each student sees only their own work.

## Success criteria

1. Students can register and log in; passwords are stored hashed, never as plain text.
2. A student only ever sees and changes their own tasks.
3. Add a task with a title, subject, due date and priority.
4. Tasks are listed with unfinished work first, then by due date, then by priority.
5. Overdue tasks are clearly highlighted.
6. Tasks can be marked done/not done, edited and deleted.
7. Filter the list by subject.
8. Invalid input (blank title, bad date, unknown subject) is rejected with a message.
9. Works on a phone-sized screen.

## Running it

Needs Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app run --debug        # then open http://127.0.0.1:5000
python -m unittest -v              # run the tests
```

The database is created automatically in `instance/planner.db`.

## Structure

| Path | Purpose |
|---|---|
| `app.py` | App factory, database helpers, all routes and validation |
| `templates/` | Jinja2 pages: `base`, `login`, `register`, `index`, `edit` |
| `static/style.css` | Styling, including a mobile layout |
| `test_app.py` | Tests with Flask's test client |

## Techniques used

- Client–server web architecture; HTTP GET vs POST (changes are only ever made by POST)
- Relational database (`users` 1–many `tasks`) with parameterised SQL queries
- Password hashing with salt (`werkzeug.security`)
- Sessions and a `login_required` decorator
- Authorisation check on every task route, so a user cannot edit another user's task by changing the URL
- Server-side validation (client-side HTML validation is a convenience only)
- Multi-key sorting in SQL (`ORDER BY done, due_date, priority`)
- Template inheritance and conditional formatting in Jinja2
- Automated tests with a temporary database

## Testing

| Test | Input | Expected | Result |
|---|---|---|---|
| Not logged in | Visit `/` | Redirect to login | Pass |
| Short username / password | "ab", "short" | Error message | Pass |
| Duplicate username | Register "alice" twice | "That username is taken" | Pass |
| Wrong password | Correct user, wrong password | Error, not logged in | Pass |
| Invalid task | Bad date, unknown subject, blank title | Error message | Pass |
| Sorting | Due 1 May and 1 Jan | 1 Jan listed first | Pass |
| Overdue | Due date in the past | Row highlighted | Pass |
| Another user's task | Bob deletes Alice's task by URL | 404, task unchanged | Pass |
| Password storage | Check the database | Hash, not the password | Pass |

## Limitations and extensions

- Forms have no CSRF tokens; a production version should add them (e.g. Flask-WTF).
- Email reminders the day before a task is due
- Teacher accounts that can set homework for a class
