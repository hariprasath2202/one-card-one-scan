from flask import Flask, render_template, request, redirect, session, send_from_directory
import sqlite3, os, random
from datetime import date

app = Flask(__name__)
app.secret_key = "one_card_one_scan"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def db():
    return sqlite3.connect("database.db")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/patient", methods=["GET","POST"])
def patient_login():
    if request.method == "POST":
        hid = request.form["health_id"]
        con = db()
        cur = con.cursor()
        cur.execute("SELECT * FROM patients WHERE health_id=?", (hid,))
        user = cur.fetchone()
        con.close()
        if user:
            otp = random.randint(100000,999999)
            session["otp"] = otp
            session["temp_hid"] = hid
            print("OTP:", otp)
            return redirect("/verify")
    return render_template("patient_login.html")

@app.route("/verify", methods=["GET","POST"])
def verify():
    if request.method == "POST":
        if int(request.form["otp"]) == session["otp"]:
            session["patient"] = session["temp_hid"]
            return redirect("/patient/dashboard")
    return render_template("verify.html")

@app.route("/patient/dashboard")
def patient_dashboard():
    if "patient" not in session:
        return redirect("/patient")
    con = db()
    cur = con.cursor()
    cur.execute("SELECT * FROM records WHERE health_id=?", (session["patient"],))
    records = cur.fetchall()
    con.close()
    return render_template("patient_dashboard.html", records=records)

@app.route("/doctor", methods=["GET","POST"])
def doctor_login():
    if request.method == "POST":
        if request.form["user"] == "doctor" and request.form["pass"] == "1234":
            session["doctor"] = True
            return redirect("/doctor/dashboard")
    return render_template("doctor_login.html")

@app.route("/doctor/dashboard", methods=["GET","POST"])
def doctor_dashboard():
    if "doctor" not in session:
        return redirect("/doctor")
    if request.method == "POST":
        hid = request.form["health_id"]
        diagnosis = request.form["diagnosis"]
        prescription = request.form["prescription"]
        file = request.files["report"]
        filename = ""
        if file:
            filename = file.filename
            file.save(os.path.join(UPLOAD_FOLDER, filename))
        con = db()
        cur = con.cursor()
        cur.execute("INSERT INTO records VALUES(NULL,?,?,?,?,?)",
                    (hid, diagnosis, prescription, filename, str(date.today())))
        con.commit()
        con.close()
    return render_template("doctor_dashboard.html")

@app.route("/admin")
def admin_dashboard():
    con = db()
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM patients")
    patients = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM records")
    records = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM records WHERE report!=''")
    reports = cur.fetchone()[0]
    cur.execute("SELECT * FROM records ORDER BY date DESC LIMIT 5")
    recent = cur.fetchall()
    con.close()
    return render_template("admin_dashboard.html",
                           patients=patients,
                           records=records,
                           reports=reports,
                           recent=recent)

@app.route("/uploads/<filename>")
def uploads(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run()
