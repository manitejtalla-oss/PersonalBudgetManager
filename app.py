from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

app = Flask(__name__)
app.secret_key = "secretkey123"

# ---------------- DATABASE ----------------

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # USERS TABLE (UPDATED)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        password TEXT,
        security_question TEXT,
        security_answer TEXT
    )
    """)

    # EXPENSES TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        date TEXT,
        category TEXT,
        amount REAL,
        description TEXT
    )
    """)

    # SALARY TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS salary (
        user_id TEXT PRIMARY KEY,
        amount REAL
    )
    """)

    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ================= AUTH =================

@app.route('/', methods=['GET', 'POST'])
def auth():
    msg = None
    mode = request.args.get("mode", "register")

    if request.method == 'POST':
        action = request.form.get("action")
        user_id = request.form['user_id']
        password = request.form['password']

        conn = get_db_connection()

        # REGISTER
        if action == "register":
            existing = conn.execute(
                "SELECT * FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            if existing:
                msg = "User ID already exists!"
                mode = "register"
            else:
                conn.execute(
                    "INSERT INTO users (user_id, password, security_question, security_answer) VALUES (?,?,?,?)",
                    (
                        user_id,
                        password,
                        request.form['security_question'],
                        request.form['security_answer']
                    )
                )
                conn.commit()
                msg = "Registered successfully! Please login."
                mode = "login"

        # LOGIN
        elif action == "login":
            user = conn.execute(
                "SELECT * FROM users WHERE user_id=? AND password=?",
                (user_id, password)
            ).fetchone()

            if user:
                session['user_id'] = user['user_id']
                conn.close()
                return redirect('/home')
            else:
                msg = "Invalid User ID or Password"
                mode = "login"

        conn.close()

    return render_template("auth.html", msg=msg, mode=mode)


# ================= FORGOT PASSWORD =================

@app.route('/forgot', methods=['GET', 'POST'])
def forgot_password():
    msg = None

    if request.method == 'POST':

        # STEP 1: Enter User ID
        if 'answer' not in request.form:
            user_id = request.form['user_id']

            conn = get_db_connection()
            user = conn.execute(
                "SELECT * FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()
            conn.close()

            if user:
                return render_template(
                    'forgot.html',
                    step=2,
                    user_id=user_id,
                    question=user['security_question']
                )
            else:
                msg = "User not found"
                return render_template('forgot.html', step=1, msg=msg)

        # STEP 2: Verify Answer + Reset Password
        else:
            user_id = request.form['user_id']
            answer = request.form['answer']
            new_password = request.form['new_password']

            conn = get_db_connection()
            user = conn.execute(
                "SELECT * FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()

            if user and user['security_answer'].lower() == answer.lower():
                conn.execute(
                    "UPDATE users SET password=? WHERE user_id=?",
                    (new_password, user_id)
                )
                conn.commit()
                conn.close()

                return redirect('/?mode=login')
            else:
                conn.close()
                msg = "Incorrect answer"
                return render_template(
                    'forgot.html',
                    step=2,
                    user_id=user_id,
                    question=user['security_question'],
                    msg=msg
                )

    return render_template('forgot.html', step=1)


# ================= HOME =================

@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect('/')
    return render_template('index.html')


# ================= ADD EXPENSE =================

@app.route('/add', methods=['GET', 'POST'])
def add():
    if 'user_id' not in session:
        return redirect('/')

    msg = None
    if request.method == 'POST':
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO expenses (user_id, date, category, amount, description) VALUES (?,?,?,?,?)",
            (session['user_id'],
             request.form['date'],
             request.form['category'],
             request.form['amount'],
             request.form['description'])
        )
        conn.commit()
        conn.close()
        msg = "Expense added successfully!"

    return render_template('add_expense.html', msg=msg)


# ================= VIEW ALL =================

@app.route('/view')
def view():
    if 'user_id' not in session:
        return redirect('/')

    conn = get_db_connection()

    expenses = conn.execute(
        "SELECT * FROM expenses WHERE user_id=?",
        (session['user_id'],)
    ).fetchall()

    total = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE user_id=?",
        (session['user_id'],)
    ).fetchone()["total"]

    conn.close()

    return render_template('view_expense.html',
                           expenses=expenses,
                           total=total)


# ================= DELETE =================

@app.route('/delete/<int:id>')
def delete(id):
    if 'user_id' not in session:
        return redirect('/')

    conn = get_db_connection()
    conn.execute(
        "DELETE FROM expenses WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )
    conn.commit()
    conn.close()

    return redirect('/view')


# ================= SALARY =================

@app.route('/salary', methods=['GET', 'POST'])
def salary():
    if 'user_id' not in session:
        return redirect('/')

    if request.method == 'POST':
        conn = get_db_connection()
        conn.execute(
            "INSERT OR REPLACE INTO salary (user_id, amount) VALUES (?,?)",
            (session['user_id'], request.form['salary'])
        )
        conn.commit()
        conn.close()
        return redirect('/analysis')

    return render_template('salary.html')


# ================= ANALYSIS =================

@app.route('/analysis', methods=['GET', 'POST'])
def analysis():
    if 'user_id' not in session:
        return redirect('/')

    conn = get_db_connection()

    selected_date = request.form.get("date")
    if not selected_date:
        selected_date = datetime.now().strftime("%Y-%m-%d")

    salary_row = conn.execute(
        "SELECT amount FROM salary WHERE user_id=?",
        (session['user_id'],)
    ).fetchone()

    salary = salary_row["amount"] if salary_row else 0
    daily_limit = salary / 30 if salary else 0

    spent_today = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE user_id=? AND date=?",
        (session['user_id'], selected_date)
    ).fetchone()["total"]

    remaining = round(daily_limit - spent_today, 2)

    rows = conn.execute(
        "SELECT category, SUM(amount) as total FROM expenses WHERE user_id=? AND date=? GROUP BY category",
        (session['user_id'], selected_date)
    ).fetchall()

    category_labels = [r["category"] for r in rows]
    category_values = [r["total"] for r in rows]

    rows = conn.execute("""
        SELECT date, SUM(amount) as total
        FROM expenses
        WHERE user_id=?
        GROUP BY date
        ORDER BY date DESC
        LIMIT 7
    """, (session['user_id'],)).fetchall()

    rows.reverse()

    date_labels = [r["date"] for r in rows]
    daily_values = [r["total"] for r in rows]

    conn.close()

    return render_template(
        "analysis.html",
        salary=salary,
        spent_today=spent_today,
        daily_limit=daily_limit,
        remaining=remaining,
        category_labels=category_labels,
        category_values=category_values,
        date_labels=date_labels,
        daily_values=daily_values
    )


# ================= DATE VIEW =================

@app.route('/date', methods=['GET', 'POST'])
def date_expense():
    if 'user_id' not in session:
        return redirect('/')

    expenses = []
    total = 0

    if request.method == 'POST':
        selected_date = request.form['date']

        conn = get_db_connection()

        expenses = conn.execute(
            "SELECT * FROM expenses WHERE user_id=? AND date=?",
            (session['user_id'], selected_date)
        ).fetchall()

        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE user_id=? AND date=?",
            (session['user_id'], selected_date)
        ).fetchone()["total"]

        conn.close()

    return render_template('date_expense.html',
                           expenses=expenses,
                           total=total)


# ================= LOGOUT =================

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ================= DELETE ACCOUNT =================

@app.route('/delete_account')
def delete_account():
    if 'user_id' not in session:
        return redirect('/')

    conn = get_db_connection()

    conn.execute("DELETE FROM expenses WHERE user_id=?", (session['user_id'],))
    conn.execute("DELETE FROM salary WHERE user_id=?", (session['user_id'],))
    conn.execute("DELETE FROM users WHERE user_id=?", (session['user_id'],))

    conn.commit()
    conn.close()

    session.clear()
    return redirect('/')


# ================= RUN =================

if __name__ == "__main__":
    app.run(debug=True)