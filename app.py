# ================= ERP v8.3 HOSTING READY =================
from flask import Flask, request, redirect, session, send_file
import sqlite3, os
from reportlab.platypus import SimpleDocTemplate, Table, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)
app.secret_key = "secret123"

# ================= DATABASE =================
def db():
    return sqlite3.connect("school.db")

def init():
    con = db()
    c = con.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT,
    subject TEXT,
    class TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS students(
    id INTEGER PRIMARY KEY,
    adm TEXT UNIQUE,
    name TEXT,
    class TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS marks(
    id INTEGER PRIMARY KEY,
    student_id INTEGER,
    subject TEXT,
    term TEXT,
    exam TEXT,
    mark REAL)""")

    con.commit()

    # default admin
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO users VALUES(NULL,'admin','admin123','admin','all','all')")
        con.commit()

init()

# ================= CONFIG =================
subjects = ["Math","Eng","Kis","Bio","Chem","Phy","Hist","Geo","CRE"]

def points(m):
    if m>=80: return 12
    elif m>=75: return 11
    elif m>=70: return 10
    elif m>=65: return 9
    elif m>=60: return 8
    elif m>=55: return 7
    elif m>=50: return 6
    elif m>=45: return 5
    elif m>=40: return 4
    elif m>=35: return 3
    elif m>=30: return 2
    else: return 1

# ================= UI =================
def page(title, body):
    return f"""
    <html>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    body{{font-family:Arial;padding:10px}}
    input,select,button{{width:100%;padding:10px;margin:5px}}
    table{{width:100%;border-collapse:collapse}}
    td,th{{border:1px solid #ccc;padding:6px;text-align:center}}
    a{{display:block;margin:6px}}
    </style>
    <h2>{title}</h2>
    {body}
    </html>
    """

# ================= LOGIN =================
@app.route("/", methods=["GET","POST"])
def login():
    if request.method=="POST":
        con=db(); c=con.cursor()
        c.execute("SELECT role FROM users WHERE username=? AND password=?",
                  (request.form["u"],request.form["p"]))
        r=c.fetchone()
        if r:
            session["user"]=request.form["u"]
            session["role"]=r[0]
            return redirect("/dashboard")
    return page("Login", """
    <form method="POST">
    <input name="u" placeholder="Username">
    <input name="p" type="password" placeholder="Password">
    <button>Login</button>
    </form>
    """)

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    return page("Dashboard", """
    <a href="/students">Students</a>
    <a href="/teachers">Teachers</a>
    <a href="/marks">Marks</a>
    <a href="/merit">Merit List</a>
    """)

# ================= STUDENTS =================
@app.route("/students", methods=["GET","POST"])
def students():
    con=db(); c=con.cursor()

    if request.method=="POST":
        try:
            c.execute("INSERT INTO students(adm,name,class) VALUES(?,?,?)",
                      (request.form["adm"],request.form["name"],request.form["class"]))
            con.commit()
        except:
            pass

    c.execute("SELECT * FROM students")
    rows=c.fetchall()

    html="""
    <form method="POST">
    <input name="adm" placeholder="ADM">
    <input name="name" placeholder="Name">
    <input name="class" placeholder="Class">
    <button>Add</button>
    </form><hr>
    """

    for r in rows:
        html+=f"{r[1]} - {r[2]} ({r[3]})<br>"

    return page("Students", html)

# ================= TEACHERS =================
@app.route("/teachers", methods=["GET","POST"])
def teachers():
    con=db(); c=con.cursor()

    if request.method=="POST":
        try:
            c.execute("""INSERT INTO users(username,password,role,subject,class)
                         VALUES(?,?,?,?,?)""",
                      (request.form["u"],request.form["p"],
                       "teacher",request.form["subject"],request.form["class"]))
            con.commit()
        except:
            pass

    c.execute("SELECT username,subject,class FROM users WHERE role='teacher'")
    rows=c.fetchall()

    html="""
    <form method="POST">
    <input name="u" placeholder="Username">
    <input name="p" placeholder="Password">
    <input name="subject" placeholder="Subject">
    <input name="class" placeholder="Class">
    <button>Add Teacher</button>
    </form><hr>
    """

    for r in rows:
        html+=f"{r[0]} - {r[1]} ({r[2]})<br>"

    return page("Teachers", html)

# ================= MARKS =================
@app.route("/marks", methods=["GET","POST"])
def marks():
    con=db(); c=con.cursor()

    if request.method=="POST":
        c.execute("""INSERT INTO marks(student_id,subject,term,exam,mark)
                     VALUES(?,?,?,?,?)""",
                  (request.form["sid"],request.form["subject"],
                   request.form["term"],request.form["exam"],
                   request.form["mark"]))
        con.commit()

    c.execute("SELECT id,adm,name FROM students")
    students=c.fetchall()

    opts="".join([f"<option value='{s[0]}'>{s[1]} {s[2]}</option>" for s in students])

    return page("Marks Entry", f"""
    <form method="POST">
    <select name="sid">{opts}</select>
    <input name="subject" placeholder="Subject">
    <input name="term" placeholder="Term">
    <input name="exam" placeholder="Exam">
    <input name="mark" placeholder="Mark">
    <button>Save</button>
    </form>
    """)

# ================= MERIT =================
@app.route("/merit")
def merit():
    con=db(); c=con.cursor()

    c.execute("SELECT id,adm,name FROM students")
    students=c.fetchall()

    results=[]
    sub_tot={s:0 for s in subjects}
    sub_cnt={s:0 for s in subjects}

    for sid,adm,name in students:
        c.execute("SELECT subject,mark FROM marks WHERE student_id=?", (sid,))
        data=dict(c.fetchall())

        total=0
        for s in subjects:
            if s in data:
                p=points(data[s])
                total+=p
                sub_tot[s]+=p
                sub_cnt[s]+=1

        results.append((adm,name,total))

    results.sort(key=lambda x:x[2], reverse=True)

    html="<table><tr><th>Rank</th><th>ADM</th><th>Name</th><th>Points</th></tr>"
    for i,r in enumerate(results,1):
        html+=f"<tr><td>{i}</td><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td></tr>"
    html+="</table><br>"

    html+="<b>Subject Means:</b><br>"
    for s in subjects:
        if sub_cnt[s]:
            html+=f"{s}: {round(sub_tot[s]/sub_cnt[s],2)} | "

    class_mean = sum(r[2] for r in results)/len(results) if results else 0
    html+=f"<br><b>Class Mean Points:</b> {round(class_mean,2)}"

    return page("Merit List", html)

# ================= REPORT =================
@app.route("/report/<int:sid>")
def report(sid):
    con=db(); c=con.cursor()

    c.execute("SELECT name,adm,class FROM students WHERE id=?", (sid,))
    row=c.fetchone()
    if not row:
        return "Student not found"

    name,adm,cls=row

    c.execute("SELECT subject,mark FROM marks WHERE student_id=?", (sid,))
    data=c.fetchall()

    file=f"{name}_report.pdf"
    doc=SimpleDocTemplate(file)
    styles=getSampleStyleSheet()

    content=[]
    content.append(Paragraph("KAVINGO SECONDARY SCHOOL", styles["Title"]))
    content.append(Paragraph(f"{name} ({adm}) - {cls}", styles["Normal"]))
    content.append(Spacer(1,10))

    table=[["Subject","Marks","Points"]]
    total=0

    for s,m in data:
        p=points(m)
        total+=p
        table.append([s,m,p])

    content.append(Table(table))
    content.append(Paragraph(f"Total Points: {total}", styles["Normal"]))
    content.append(Paragraph("Class Teacher: ____________", styles["Normal"]))
    content.append(Paragraph("Principal: ____________", styles["Normal"]))

    doc.build(content)

    return send_file(file, as_attachment=True)

# ================= RUN =================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)