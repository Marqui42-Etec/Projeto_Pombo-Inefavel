import sqlite3
from flask import Flask, redirect, render_template, request, session

app = Flask(__name__)
app.secret_key = "Trabalho_BD"
ADMIN = "Admin@gmail"

def banco():
    db = sqlite3.connect("usuarios.db")
    db.row_factory = sqlite3.Row
    return db

with banco() as db:
    db.execute("""CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY, nome TEXT, nascimento TEXT,
        email TEXT UNIQUE COLLATE NOCASE, senha TEXT, data TEXT DEFAULT 'Ainda não entrou')""")
    db.execute("INSERT OR IGNORE INTO usuarios (nome, email, senha) VALUES (?, ?, ?)",
               ("Administrador", ADMIN, "admin"))
db.close()

@app.route("/", methods=["GET", "POST"])
def login():
    mensagem = "Conta criada. Faça login." if request.args.get("criada") else ""
    if request.method == "POST":
        with banco() as db:
            usuario = db.execute("SELECT * FROM usuarios WHERE email=? AND senha=?",
                                 (request.form["email"].strip(), request.form["senha"])).fetchone()
            if usuario:
                db.execute("UPDATE usuarios SET data=strftime('%d/%m/%Y %H:%M:%S','now','localtime') WHERE id=?",
                           (usuario["id"],))
                session["email"] = usuario["email"]
                return redirect("/admin" if usuario["email"] == ADMIN else "/hello")
        mensagem = "E-mail ou senha incorretos."
    return render_template("login.html", mensagem=mensagem, email=request.form.get("email", ""))

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    mensagem = ""
    if request.method == "POST":
        dados = request.form
        try:
            with banco() as db:
                db.execute("INSERT INTO usuarios (nome, nascimento, email, senha) VALUES (?, ?, ?, ?)",
                           (dados["nome"].strip(), dados["nascimento"], dados["email"].strip(), dados["senha"]))
            return redirect("/?criada=1")
        except sqlite3.IntegrityError:
            mensagem = "Este e-mail já está cadastrado."
    return render_template("cadastro.html", mensagem=mensagem, dados=request.form)

@app.route("/admin")
def admin():
    if session.get("email") != ADMIN:
        return redirect("/")
    with banco() as db:
        usuarios = db.execute("SELECT * FROM usuarios ORDER BY id").fetchall()
    return render_template("admin.html", usuarios=usuarios)

@app.route("/hello")
def hello():
    return render_template("hello.html") if "email" in session else redirect("/")

@app.route("/sair", methods=["POST"])
def sair():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run()
