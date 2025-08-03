from flask import Flask, render_template, request, redirect, send_file, session, url_for
import json
from collections import defaultdict
import openpyxl
from openpyxl.styles import Font
import io
from functools import wraps

app = Flask(__name__)
app.secret_key = "your_secret_key_here"  # Change this to a strong secret key

DATA_FILE = "data.json"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "raam123"  # Change this to your admin password

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

@app.route("/", methods=["GET", "POST"])
def home():
    data = load_data()
    groups = defaultdict(list, {int(k): v for k, v in data.items()})

    numbers = range(1, 21)
    available_numbers = [num for num in numbers if len(groups[num]) < 3]

    error = ""

    if request.method == "POST":
        name = request.form["name"].strip()
        number = int(request.form["number"])

        if not name:
            error = "Name cannot be empty."
        elif number not in available_numbers:
            error = f"Number {number} already has 3 students. Choose another."
        else:
            groups[number].append(name)
            save_data(groups)
            return redirect("/success")

    return render_template("form.html", error=error, available_numbers=available_numbers)

@app.route("/success")
def success():
    return "<h2>✅ Your group choice is recorded! Thank you.</h2><a href='/'>Back to form</a>"

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        else:
            error = "Invalid username or password"
            return render_template("login.html", error=error)
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("login"))

@app.route("/admin")
@login_required
def admin():
    data = load_data()
    return render_template("admin.html", data=data)

@app.route("/download_excel")
@login_required
def download_excel():
    data = load_data()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Teams"

    ws.append(["Team Number", "Member 1", "Member 2", "Member 3"])
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for number in sorted(data.keys(), key=lambda x: int(x)):
        names = data[number]
        while len(names) < 3:
            names.append("")
        ws.append([f"Team {number}"] + names[:3])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        download_name="Raam_Teams.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/clear_data")
@login_required
def clear_data():
    save_data({})
    return "<h3>✅ All data has been cleared!</h3><a href='/admin'>Back to Admin</a>"

if __name__ == "__main__":
    # Listen on all interfaces (0.0.0.0) to allow LAN access
    app.run(host="0.0.0.0", port=5000, debug=True)
