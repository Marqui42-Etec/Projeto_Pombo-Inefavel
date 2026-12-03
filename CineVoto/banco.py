"""Persistência da enquete em SQLite (padrão) ou MySQL."""
import os
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Banco:
    def __init__(self, config):
        self.config = config
        self.motor = config["DB_ENGINE"].lower()
        if self.motor not in {"sqlite", "mysql"}:
            raise ValueError("DB_ENGINE deve ser sqlite ou mysql.")
        self.parametro = "%s" if self.motor == "mysql" else "?"
        if self.motor == "sqlite":
            Path(config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def cursor(self):
        if self.motor == "mysql":
            import pymysql

            conexao = pymysql.connect(
                host=os.getenv("MYSQL_HOST", "127.0.0.1"),
                port=int(os.getenv("MYSQL_PORT", 3306)),
                user=os.environ["MYSQL_USER"],
                password=os.environ["MYSQL_PASSWORD"],
                database=os.getenv("MYSQL_DATABASE", "cineurna"),
                charset="utf8mb4",
            )
        else:
            conexao = sqlite3.connect(self.config["DATABASE"], timeout=10)
        try:
            cursor = conexao.cursor()
            try:
                yield cursor
                conexao.commit()
            finally:
                cursor.close()
        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def inicializar(self):
        # Identificadores tratados como binários para preservar maiúsculas nos tokens.
        tipo_id = "VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin" if self.motor == "mysql" else "TEXT"
        with self.cursor() as cursor:
            cursor.execute(f"""CREATE TABLE IF NOT EXISTS votos (
                participante {tipo_id} PRIMARY KEY, filme VARCHAR(128) NOT NULL
            )""")
            cursor.execute(f"""CREATE TABLE IF NOT EXISTS configuracao (
                nome {tipo_id} PRIMARY KEY, valor VARCHAR(128) NOT NULL
            )""")
            numeracao = "INTEGER PRIMARY KEY AUTO_INCREMENT" if self.motor == "mysql" else "INTEGER PRIMARY KEY"
            cursor.execute(f"""CREATE TABLE IF NOT EXISTS usuarios (
                id {numeracao}, nome VARCHAR(100) NOT NULL, nascimento VARCHAR(10),
                email VARCHAR(254) NOT NULL UNIQUE, senha_hash VARCHAR(255) NOT NULL,
                data VARCHAR(30) NOT NULL DEFAULT 'Ainda não entrou'
            )""")
            if not self.config["SECRET_KEY"]:
                inserir = "INSERT IGNORE" if self.motor == "mysql" else "INSERT OR IGNORE"
                cursor.execute(
                    f"{inserir} INTO configuracao (nome, valor) VALUES ('chave', {self.parametro})",
                    (secrets.token_hex(32),),
                )
                cursor.execute("SELECT valor FROM configuracao WHERE nome = 'chave'")
                self.config["SECRET_KEY"] = cursor.fetchone()[0]

    def cadastrar(self, nome, nascimento, email, senha_hash):
        p = self.parametro
        try:
            with self.cursor() as cursor:
                cursor.execute(f"INSERT INTO usuarios (nome, nascimento, email, senha_hash) VALUES ({p},{p},{p},{p})",
                               (nome, nascimento, email, senha_hash))
        except Exception:
            if self.buscar_usuario(email):
                return False
            raise
        return True

    def buscar_usuario(self, email):
        with self.cursor() as cursor:
            cursor.execute(f"SELECT id, nome, senha_hash FROM usuarios WHERE email = {self.parametro}", (email,))
            return cursor.fetchone()

    def registrar_login(self, usuario_id, data):
        with self.cursor() as cursor:
            cursor.execute(f"UPDATE usuarios SET data={self.parametro} WHERE id={self.parametro}", (data, usuario_id))

    def listar_usuarios(self):
        with self.cursor() as cursor:
            cursor.execute("SELECT id, nome, email, data FROM usuarios ORDER BY id")
            return [dict(zip(("id", "nome", "email", "data"), linha)) for linha in cursor.fetchall()]

    def apurar(self, participante):
        with self.cursor() as cursor:
            cursor.execute(f"""
                SELECT filme, COUNT(*), MAX(CASE WHEN participante = {self.parametro} THEN 1 ELSE 0 END)
                FROM votos GROUP BY filme
            """, (participante,))
            contagem = {}
            escolha = None
            for filme, quantidade, escolhido in cursor.fetchall():
                contagem[filme] = quantidade
                if escolhido:
                    escolha = filme
        return contagem, escolha

    def votar(self, participante, filme):
        if self.motor == "mysql":
            comando = """INSERT INTO votos (participante, filme) VALUES (%s, %s)
                         ON DUPLICATE KEY UPDATE filme = %s"""
            valores = (participante, filme, filme)
        else:
            comando = """INSERT INTO votos (participante, filme) VALUES (?, ?)
                         ON CONFLICT (participante) DO UPDATE SET filme = excluded.filme"""
            valores = (participante, filme)
        with self.cursor() as cursor:
            cursor.execute(comando, valores)
