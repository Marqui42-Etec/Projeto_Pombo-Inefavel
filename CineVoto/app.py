"""Pesquisa de cinema da turma: formulário, registro dos votos e apuração."""

import os
import secrets
from datetime import datetime, timedelta
from hmac import compare_digest
from pathlib import Path


from werkzeug.security import check_password_hash, generate_password_hash

from flask import Flask, flash, redirect, render_template, request, session, url_for

if __package__:
    from .banco import Banco
    from .catalogo import FILMES
else:
    from banco import Banco
    from catalogo import FILMES


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DB_ENGINE=os.getenv("DB_ENGINE", "sqlite"),
        DATABASE=Path(app.instance_path) / "cinema.sqlite3",
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(days=365),
        MAX_CONTENT_LENGTH=8 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    banco = Banco(app.config)
    banco.inicializar()

    slugs = {filme["slug"] for filme in FILMES}

    admin_email = "admin@gmail"
    admin_senha = os.getenv("CINE_ADMIN_SENHA")
    if admin_senha and not banco.buscar_usuario(admin_email):
        banco.cadastrar("Administrador", "", admin_email, generate_password_hash(admin_senha))

    @app.context_processor
    def recursos_visuais():
        def recurso_url(nome, reserva):
            if not (Path(app.static_folder) / nome).is_file():
                nome = reserva
            return url_for("static", filename=nome)

        return {"recurso_url": recurso_url}

    @app.before_request
    def verificar_sessao():
        if request.endpoint in (None, "static"):
            return
        if request.endpoint not in {"login", "cadastro"} and "usuario_id" not in session:
            return redirect(url_for("login"))
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        if request.method == "POST":
            token = request.form.get("csrf_token", "")
            if not compare_digest(token.encode(), session["csrf_token"].encode()):
                return "Formulário expirado. Recarregue a página e tente novamente.", 403

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "usuario_id" in session:
            return redirect(url_for("index"))
        email = request.form.get("email", "").strip().lower()
        mensagem = "Conta criada. Faça login." if request.args.get("criada") else ""
        if request.method == "POST":
            usuario = banco.buscar_usuario(email)
            if usuario and check_password_hash(usuario[2], request.form.get("senha", "")):
                session.clear()
                session.update(usuario_id=usuario[0], nome=usuario[1], admin=email == admin_email,
                               csrf_token=secrets.token_urlsafe(32))
                banco.registrar_login(usuario[0], datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
                return redirect(url_for("admin" if session["admin"] else "index"))
            mensagem = "E-mail ou senha incorretos."
        return render_template("login.html", mensagem=mensagem, email=email)

    @app.route("/cadastro", methods=["GET", "POST"])
    def cadastro():
        dados = request.form
        mensagem = ""
        if request.method == "POST":
            nome = dados.get("nome", "").strip()
            nascimento = dados.get("nascimento", "")
            email = dados.get("email", "").strip().lower()
            senha = dados.get("senha", "")
            if not (0 < len(nome) <= 100 and 0 < len(nascimento) <= 10 and
                    "@" in email and len(email) <= 254 and 0 < len(senha) <= 128):
                mensagem = "Confira os campos do cadastro."
            elif email == admin_email:
                mensagem = "Este e-mail é reservado."
            elif banco.cadastrar(nome, nascimento, email, generate_password_hash(senha)):
                return redirect(url_for("login", criada=1))
            else:
                mensagem = "Este e-mail já está cadastrado."
        return render_template("cadastro.html", mensagem=mensagem, dados=dados)

    @app.get("/admin")
    def admin():
        if not session.get("admin"):
            return redirect(url_for("index"))
        return render_template("admin.html", usuarios=banco.listar_usuarios())

    @app.post("/sair")
    def sair():
        session.clear()
        return redirect(url_for("login"), code=303)

    def participante():
        return f"conta:{session['usuario_id']}"

    def contexto():
        contagem, escolha = banco.apurar(participante())
        total = sum(contagem.get(slug, 0) for slug in slugs)
        ranking = []
        for filme in FILMES:
            quantidade = contagem.get(filme["slug"], 0)
            percentual = round(100 * quantidade / total, 1) if total else 0
            ranking.append({**filme, "votos": quantidade, "percentual": percentual})
        ranking.sort(key=lambda item: -item["votos"])
        return dict(filmes=FILMES, voto=escolha,
                    total=total, ranking=ranking, csrf_token=session["csrf_token"])

    @app.get("/")
    def index():
        return render_template("index.html", **contexto())

    @app.get("/resultados")
    def resultados():
        return render_template("resultados.html", **contexto())

    @app.post("/votar")
    def votar():
        filme = request.form.get("filme", "")
        if filme not in slugs:
            flash("Escolha um filme da lista antes de confirmar.", "erro")
            return render_template("index.html", **contexto()), 400
        banco.votar(participante(), filme)
        flash("Seu voto foi registrado.", "sucesso")
        return redirect(url_for("resultados"), code=303)

    return app


if __name__ == "__main__":
    create_app().run()
