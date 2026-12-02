"""
Personal Expense Tracker - a simple Flask + SQLite web app.

Run:  python app.py   then open http://127.0.0.1:5000
"""
import sqlite3
from datetime import date, datetime

from flask import Flask, flash, g, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = "change-this-secret-key"   # needed for flash() messages
DATABASE = "expenses.db"

# To add/remove a category, just edit this list.
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]


# ---------------------------------------------------------------- database
def get_db():
    """Open one database connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row      # lets us use row["amount"]
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the expenses table if it does not exist."""
    db = sqlite3.connect(DATABASE)
    db.execute(
        """CREATE TABLE IF NOT EXISTS expenses (
               id          INTEGER PRIMARY KEY AUTOINCREMENT,
               amount      REAL    NOT NULL,
               category    TEXT    NOT NULL,
               date        TEXT    NOT NULL,   -- stored as YYYY-MM-DD
               description TEXT
           )"""
    )
    db.commit()
    db.close()


# ---------------------------------------------------------------- helpers
def validate_form(form):
    """Return (cleaned_data, error_message). error_message is None if OK."""
    try:
        amount = float(form.get("amount", ""))
    except ValueError:
        return None, "Amount must be a number."
    if amount <= 0:
        return None, "Amount must be greater than zero."

    category = form.get("category", "")
    if category not in CATEGORIES:
        return None, "Please choose a valid category."

    expense_date = form.get("date", "")
    try:
        datetime.strptime(expense_date, "%Y-%m-%d")
    except ValueError:
        return None, "Please enter a valid date."

    description = form.get("description", "").strip()
    return (amount, category, expense_date, description), None


# ---------------------------------------------------------------- pages
@app.route("/")
def index():
    """List expenses, with optional filters (category, from date, to date)."""
    category = request.args.get("category", "")
    start = request.args.get("start", "")
    end = request.args.get("end", "")

    # Build the SQL query step by step depending on which filters are used.
    query = "SELECT * FROM expenses WHERE 1=1"
    params = []
    if category:
        query += " AND category = ?"
        params.append(category)
    if start:
        query += " AND date >= ?"
        params.append(start)
    if end:
        query += " AND date <= ?"
        params.append(end)
    query += " ORDER BY date DESC, id DESC"

    db = get_db()
    expenses = db.execute(query, params).fetchall()
    filtered_total = sum(e["amount"] for e in expenses)

    # Total for the current month (e.g. "2026-12")
    this_month = date.today().strftime("%Y-%m")
    row = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses "
        "WHERE strftime('%Y-%m', date) = ?",
        (this_month,),
    ).fetchone()

    return render_template(
        "index.html",
        expenses=expenses,
        categories=CATEGORIES,
        filtered_total=filtered_total,
        month_total=row["total"],
        month_name=date.today().strftime("%B %Y"),
        selected_category=category,
        start=start,
        end=end,
    )


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        data, error = validate_form(request.form)
        if error:
            flash(error, "error")
            return render_template("form.html", categories=CATEGORIES,
                                   expense=request.form, title="Add Expense")
        db = get_db()
        db.execute(
            "INSERT INTO expenses (amount, category, date, description) VALUES (?, ?, ?, ?)",
            data,
        )
        db.commit()
        flash("Expense added.", "success")
        return redirect(url_for("index"))

    # GET: show an empty form with today's date pre-filled
    return render_template("form.html", categories=CATEGORIES,
                           expense={"date": date.today().isoformat()}, title="Add Expense")


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit(expense_id):
    db = get_db()
    expense = db.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    if expense is None:
        flash("Expense not found.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        data, error = validate_form(request.form)
        if error:
            flash(error, "error")
            return render_template("form.html", categories=CATEGORIES,
                                   expense=request.form, title="Edit Expense")
        db.execute(
            "UPDATE expenses SET amount = ?, category = ?, date = ?, description = ? WHERE id = ?",
            data + (expense_id,),
        )
        db.commit()
        flash("Expense updated.", "success")
        return redirect(url_for("index"))

    return render_template("form.html", categories=CATEGORIES,
                           expense=expense, title="Edit Expense")


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    db = get_db()
    db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    db.commit()
    flash("Expense deleted.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    """Summary of one month: total, count, per-category breakdown, plus monthly history."""
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    db = get_db()

    summary = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
        "FROM expenses WHERE strftime('%Y-%m', date) = ?", (month,)
    ).fetchone()

    by_category = db.execute(
        "SELECT category, SUM(amount) AS total FROM expenses "
        "WHERE strftime('%Y-%m', date) = ? GROUP BY category ORDER BY total DESC",
        (month,),
    ).fetchall()

    by_month = db.execute(
        "SELECT month, total FROM ("
        "SELECT strftime('%Y-%m', date) AS month, SUM(amount) AS total "
        "FROM expenses GROUP BY month ORDER BY month DESC LIMIT 6"
        ") ORDER BY month ASC"
    ).fetchall()

    all_time = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses"
    ).fetchone()

    # Used to scale the bars (largest bar = 100% width)
    max_cat = max((r["total"] for r in by_category), default=1)
    max_month = max((r["total"] for r in by_month), default=1)

    return render_template(
        "dashboard.html", month=month, summary=summary, by_category=by_category,
        by_month=by_month, all_time=all_time["total"], max_cat=max_cat, max_month=max_month,
        chart_colors=["#7467e8", "#27b6a5", "#f0a66a", "#e66f95", "#69a8e7", "#ad83df", "#88bf72"],
    )


init_db()   # make sure the table exists whenever the app starts

if __name__ == "__main__":
    app.run(debug=True)
