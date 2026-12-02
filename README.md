# Personal Expense Tracker

Simple web app (Python Flask + SQLite) to add, edit, delete and filter expenses
and see a dashboard of spending summaries.

## How to run
1. Install Python 3.8+
2. (Optional) create a virtual environment:  `python -m venv venv`  then activate it
3. Install Flask:  `pip install -r requirements.txt`
4. Start the app:  `python app.py`
5. Open http://127.0.0.1:5000 in your browser

The database file `expenses.db` is created automatically on first run.

## Files
- app.py            - all backend code (routes + database)
- templates/        - HTML pages (Jinja2)
- static/style.css  - styling
