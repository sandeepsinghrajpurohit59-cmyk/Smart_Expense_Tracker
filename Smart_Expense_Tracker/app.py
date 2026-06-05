from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.secret_key = "expense_tracker_secret"


# DATABASE
def init_db():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    password TEXT,
    phone TEXT,
    address TEXT,
    photo TEXT
)
""")
    # Expenses Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL,
        category TEXT,
        date TEXT,
        description TEXT,
        user_email TEXT
    )
    """)

    # Income Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS income(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL,
        source TEXT,
        date TEXT,
        description TEXT,
        user_email TEXT
    )
    """)

    cursor.execute("""
CREATE TABLE IF NOT EXISTS budget(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount REAL,
    user_email TEXT
)
""")

    conn.commit()
    conn.close()


init_db()


# HOME
@app.route("/")
def home():
    return render_template("index.html")


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users(name,email,password) VALUES(?,?,?)",
            (name, email, password)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:
            session["user"] = email
            return redirect(url_for("dashboard"))

        else:
            return render_template(
                "login.html",
                error="Invalid Email or Password"
            )

    return render_template("login.html")

# DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    filter_type = request.args.get("filter", "all")
    category_filter = request.args.get("category", "all")
    month_filter = request.args.get("month", "all")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Transactions Filter
    if filter_type == "income":

        cursor.execute(
            """
            SELECT id, date, source, amount, 'Income'
            FROM income
            WHERE user_email=?
            ORDER BY date DESC
            """,
            (session["user"],)
        )

    elif filter_type == "expense":

        cursor.execute(
            """
            SELECT id, date, category, amount, 'Expense'
            FROM expenses
            WHERE user_email=?
            ORDER BY date DESC
            """,
            (session["user"],)
        )

    else:

        cursor.execute(
            """
            SELECT id, date, category, amount, 'Expense'
            FROM expenses
            WHERE user_email=?

            UNION ALL

            SELECT id, date, source, amount, 'Income'
            FROM income
            WHERE user_email=?

            ORDER BY date DESC
            """,    
            (session["user"], session["user"])
        )

    transactions = cursor.fetchall()

    filtered_transactions = []

    for transaction in transactions:

        keep = True

        if category_filter != "all":

            if transaction[2] != category_filter:
                keep = False

        if month_filter != "all":

            if transaction[1][5:7] != month_filter:
                keep = False

        if keep:
            filtered_transactions.append(transaction)

    transactions = filtered_transactions

    filtered_income = 0
    filtered_expense = 0

    for transaction in transactions:

        if transaction[4] == "Income":
            filtered_income += float(transaction[3])

        else:
            filtered_expense += float(transaction[3])
    # Total Expense
    cursor.execute(
        """
        SELECT SUM(amount)
        FROM expenses
        WHERE user_email=?
        """,
        (session["user"],)
    )

    total_expense = cursor.fetchone()[0] or 0

    # Total Income
    cursor.execute(
        """
        SELECT SUM(amount)
        FROM income
        WHERE user_email=?
        """,
        (session["user"],)
    )

    total_income = cursor.fetchone()[0] or 0

    # Balance
    balance = total_income - total_expense

    # User Data
    cursor.execute(
        """
        SELECT name, photo
        FROM users
        WHERE email=?
        """,
        (session["user"],)
    )

    user_data = cursor.fetchone()

    if user_data:
        user_name = user_data[0]
        user_photo = user_data[1]
    else:
        user_name = "User"
        user_photo = None

# Top Spending Category
    cursor.execute(
        """
        SELECT category, SUM(amount)
        FROM expenses
        WHERE user_email=?
        GROUP BY category
        ORDER BY SUM(amount) DESC
        LIMIT 1
        """,
        (session["user"],)
    )

    top_category = cursor.fetchone()

    if top_category:
        top_category_name = top_category[0]
        top_category_amount = top_category[1]
    else:
        top_category_name = "No Data"
        top_category_amount = 0
        
    cursor.execute(
    """
    SELECT amount
    FROM budget
    WHERE user_email=?
    ORDER BY id DESC
    LIMIT 1
    """,
    (session["user"],)
    )

    budget = cursor.fetchone()

    if budget:
        budget_amount = budget[0]
    else:
        budget_amount = 0
        
    # Total Transactions
    total_transactions = len(transactions)

    # Savings
    savings = total_income - total_expense

    # Highest Expense Category
    highest_category = top_category_name
    conn.close()
    
    selected_filter = request.args.get("filter", "all")
    selected_category = request.args.get("category", "all")
    selected_month = request.args.get("month", "all")
    print("Budget Amount =", budget_amount)
    return render_template(
        "dashboard.html",
        transactions=transactions,
        total_expense=total_expense,
        total_income=total_income,
        filtered_income=filtered_income,
        filtered_expense=filtered_expense,
        selected_filter=selected_filter,
        selected_category=selected_category,
        selected_month=selected_month,
        balance=balance,
        user_name=user_name,
        user_photo=user_photo,
        filter_type=filter_type,
        category_filter=category_filter,
        month_filter=month_filter,
        top_category_name=top_category_name,
        top_category_amount=top_category_amount,
        total_transactions=total_transactions,
        savings=savings,
        highest_category=highest_category,
        budget_amount=budget_amount
    )
@app.route("/delete_transaction/<int:transaction_id>")
def delete_transaction(transaction_id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Delete from expenses
    cursor.execute(
        """
        DELETE FROM expenses
        WHERE id=? AND user_email=?
        """,
        (transaction_id, session["user"])
    )

    # Delete from income
    cursor.execute(
        """
        DELETE FROM income
        WHERE id=? AND user_email=?
        """,
        (transaction_id, session["user"])
    )

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))

@app.route("/add_expense", methods=["GET", "POST"])
def add_expense():

    if "user" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":

        amount = request.form["amount"]
        category = request.form["category"]
        date = request.form["date"]
        description = request.form["description"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO expenses
            (amount, category, date, description, user_email)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                amount,
                category,
                date,
                description,
                session["user"]
            )
        )

        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    return render_template("add_expense.html")


# ADD INCOME
@app.route("/add_income", methods=["GET", "POST"])
def add_income():

    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        amount = request.form["amount"]
        source = request.form["source"]
        date = request.form["date"]
        description = request.form["description"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO income
            (amount, source, date, description, user_email)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                amount,
                source,
                date,
                description,
                session["user"]
            )
        )

        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    return render_template("add_income.html")

@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user" not in session:
        return redirect(url_for("login"))   

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":

        name = request.form["name"]
        phone = request.form["phone"]
        address = request.form["address"]

        photo = request.files.get("photo")

        filename = None

        if photo and photo.filename != "":

            filename = secure_filename(photo.filename)

            photo.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

            cursor.execute(
                """
                UPDATE users
                SET name=?, phone=?, address=?, photo=?
                WHERE email=?
                """,
                (
                    name,
                    phone,
                    address,
                    filename,
                    session["user"]
                )
            )

        else:

            cursor.execute(
                """
                UPDATE users
                SET name=?, phone=?, address=?
                WHERE email=?
                """,
                (
                    name,
                    phone,
                    address,
                    session["user"]
                )
            )

        conn.commit()
        conn.close()

        return redirect(url_for("profile"))

    cursor.execute(
        """
        SELECT name,email,phone,address,photo
        FROM users
        WHERE email=?
        """,
        (session["user"],)
    )

    user = cursor.fetchone()

    conn.close()

    return render_template(
        "edit_profile.html",
        user=user
    )

@app.route("/change_password", methods=["GET","POST"])
def change_password():

    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT password
            FROM users
            WHERE email=?
            """,
            (session["user"],)
        )

        user = cursor.fetchone()

        if user and user[0] == current_password:

            cursor.execute(
                """
                UPDATE users
                SET password=?
                WHERE email=?
                """,
                (new_password, session["user"])
            )

            conn.commit()
            conn.close()

            return render_template(
                "change_password.html",
                success="Password Changed Successfully!"
            )

        conn.close()

        return render_template(
            "change_password.html",
            error="Current Password is Incorrect!"
        )

    return render_template("change_password.html")

# LOGOUT
@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect(url_for("login"))
#App Route
@app.route("/reports")
def reports():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Total Income
    cursor.execute(
        "SELECT SUM(amount) FROM income WHERE user_email=?",
        (session["user"],)
    )
    total_income = cursor.fetchone()[0] or 0

    # Total Expense
    cursor.execute(
        "SELECT SUM(amount) FROM expenses WHERE user_email=?",
        (session["user"],)
    )
    total_expense = cursor.fetchone()[0] or 0

    savings = total_income - total_expense

    # Category Wise Expense
    cursor.execute(
        """
        SELECT category, SUM(amount)
        FROM expenses
        WHERE user_email=?
        GROUP BY category
        ORDER BY SUM(amount) DESC
        """,
        (session["user"],)
    )

    category_data = cursor.fetchall()

    categories = [row[0] for row in category_data]
    category_amounts = [row[1] for row in category_data]

    # Monthly Expenses
    cursor.execute(
        """
        SELECT substr(date,6,2), SUM(amount)
        FROM expenses
        WHERE user_email=?
        GROUP BY substr(date,6,2)
        ORDER BY substr(date,6,2)
        """,
        (session["user"],)
    )

    monthly_data = cursor.fetchall()

    month_names = {
        "01":"Jan","02":"Feb","03":"Mar","04":"Apr",
        "05":"May","06":"Jun","07":"Jul","08":"Aug",
        "09":"Sep","10":"Oct","11":"Nov","12":"Dec"
    }

    months = []
    monthly_expenses = []

    for month, amount in monthly_data:
        months.append(month_names.get(month, month))
        monthly_expenses.append(amount)

    conn.close()

    health_score = 100

    if total_income > 0:
        health_score = round((savings / total_income) * 100, 1)

    return render_template(
        "reports.html",
        total_income=total_income,
        total_expense=total_expense,
        savings=savings,
        health_score=health_score,
        categories=categories,
        category_amounts=category_amounts,
        category_data=category_data,
        months=months,
        monthly_expenses=monthly_expenses
    )
@app.route("/profile")
def profile():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT name,email,phone,address,photo
        FROM users
        WHERE email=?
        """,
        (session["user"],)
    )

    user = cursor.fetchone()

    conn.close()

    return render_template(
        "profile.html",
        user=user
    )
@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE users
            SET password=?
            WHERE email=?
            """,
            (password, email)
        )

        conn.commit()
        conn.close()

        return render_template(
            "forgot_password.html",
            message="Password Updated Successfully!"
        )

    return render_template(
        "forgot_password.html"
    )

@app.route("/notifications")
def notifications():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("notifications.html")


@app.route("/privacy")
def privacy():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("privacy.html")


@app.route("/security")
def security():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("security.html")

@app.route("/budget", methods=["GET", "POST"])
def budget():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":

        budget_amount = request.form["budget"]

        cursor.execute(
            """
            DELETE FROM budget
            WHERE user_email=?
            """,
            (session["user"],)
        )

        cursor.execute(
            """
            INSERT INTO budget(amount,user_email)
            VALUES(?,?)
            """,
            (
                budget_amount,
                session["user"]
            )
        )

        conn.commit()

    cursor.execute(
        """
        SELECT amount
        FROM budget
        WHERE user_email=?
        """,
        (session["user"],)
    )

    result = cursor.fetchone()

    budget_amount = result[0] if result else 0

    cursor.execute(
        """
        SELECT SUM(amount)
        FROM expenses
        WHERE user_email=?
        """,
        (session["user"],)
    )

    total_expense = cursor.fetchone()[0] or 0

    remaining = budget_amount - total_expense

    conn.close()

    return render_template(
        "budget.html",
        budget_amount=budget_amount,
        total_expense=total_expense,
        remaining=remaining
    )

@app.route("/reset_data", methods=["POST"])
def reset_data():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE user_email=?",
        (session["user"],)
    )

    cursor.execute(
        "DELETE FROM income WHERE user_email=?",
        (session["user"],)
    )

    cursor.execute(
        "DELETE FROM budget WHERE user_email=?",
        (session["user"],)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))

@app.route("/edit_transaction/<int:transaction_id>", methods=["GET", "POST"])
def edit_transaction(transaction_id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Check Expenses Table
    cursor.execute("""
        SELECT id, amount, category, date, description
        FROM expenses
        WHERE id=? AND user_email=?
    """, (transaction_id, session["user"]))

    expense = cursor.fetchone()

    if expense:

        if request.method == "POST":

            amount = request.form["amount"]
            category = request.form["category"]
            date = request.form["date"]
            description = request.form["description"]

            cursor.execute("""
                UPDATE expenses
                SET amount=?,
                    category=?,
                    date=?,
                    description=?
                WHERE id=?
            """, (
                amount,
                category,
                date,
                description,
                transaction_id
            ))

            conn.commit()
            conn.close()

            return redirect(url_for("dashboard"))

        conn.close()

        return render_template(
            "edit_transaction.html",
            transaction=expense,
            transaction_type="Expense"
        )

    # Check Income Table
    cursor.execute("""
        SELECT id, amount, source, date
        FROM income
        WHERE id=? AND user_email=?
    """, (transaction_id, session["user"]))

    income = cursor.fetchone()

    if income:

        if request.method == "POST":

            amount = request.form["amount"]
            source = request.form["source"]
            date = request.form["date"]

            cursor.execute("""
                UPDATE income
                SET amount=?,
                    source=?,
                    date=?
                WHERE id=?
            """, (
                amount,
                source,
                date,
                transaction_id
            ))

            conn.commit()
            conn.close()

            return redirect(url_for("dashboard"))

        conn.close()

        return render_template(
            "edit_transaction.html",
            transaction=income,
            transaction_type="Income"
        )

    conn.close()
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)