import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app import create_app
from catalogo import FILMES


class CineVotoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'teste.sqlite3'
        with patch.dict(os.environ, {'CINE_ADMIN_SENHA': 'senha-de-teste-temporaria'}):
            self.app = create_app({'TESTING': True, 'DB_ENGINE': 'sqlite', 'DATABASE': self.db, 'SECRET_KEY': 'chave-apenas-de-teste'})
        self.client = self.app.test_client()

    def post(self, route, **dados):
        with self.client.session_transaction() as sessao:
            dados['csrf_token'] = sessao['csrf_token']
        return self.client.post(route, data=dados)

    def cadastro(self, email='aluno@example.test'):
        self.client.get('/cadastro')
        return self.post('/cadastro', nome='Aluno Teste', nascimento='2008-01-01', email=email, senha='senha-de-teste')

    def login(self, email='aluno@example.test', senha='senha-de-teste'):
        self.client.get('/login')
        return self.post('/login', email=email, senha=senha)

    def test_protecao_rotas(self):
        for rota in ['/', '/resultados', '/admin']:
            self.assertEqual(self.client.get(rota).status_code, 302)
        self.client.get('/login')
        self.assertEqual(self.client.post('/login', data={}).status_code, 403)

    def test_cadastro_login_e_hash(self):
        self.assertEqual(self.cadastro().status_code, 302)
        self.assertIn('já está cadastrado'.encode(), self.cadastro().data)
        self.assertIn('incorretos'.encode(), self.login(senha='errada').data)
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(self.client.get('/').status_code, 200)
        with closing(sqlite3.connect(self.db)) as conn:
            senha_hash = conn.execute('SELECT senha_hash FROM usuarios WHERE email=?', ('aluno@example.test',)).fetchone()[0]
        self.assertNotEqual(senha_hash, 'senha-de-teste')
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.assertEqual(self.post('/sair').status_code, 303)
        self.assertEqual(self.client.get('/').status_code, 302)

    def test_voto_invalido_e_atualizacao(self):
        self.cadastro()
        self.login()
        self.assertEqual(self.post('/votar', filme='inexistente').status_code, 400)
        for filme in FILMES[:2]:
            self.assertEqual(self.post('/votar', filme=filme['slug']).status_code, 303)
        with closing(sqlite3.connect(self.db)) as conn:
            votos = conn.execute('SELECT filme FROM votos').fetchall()
        self.assertEqual(votos, [(FILMES[1]['slug'],)])
        resultado = self.client.get('/resultados')
        self.assertEqual(resultado.status_code, 200)
        self.assertIn(b'100%', resultado.data)

    def test_apuracao_empate(self):
        for i, filme in enumerate(FILMES[:2]):
            email = f'aluno{i}@example.test'
            self.cadastro(email)
            self.login(email)
            self.post('/votar', filme=filme['slug'])
            if i == 0:
                self.post('/sair')
        resultado = self.client.get('/resultados')
        self.assertIn(b'empate entre 2 filmes', resultado.data)
        self.assertIn(b'50%', resultado.data)

    def test_administrador(self):
        self.cadastro()
        self.login('admin@gmail', 'senha-de-teste-temporaria')
        resposta = self.client.get('/admin')
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(b'aluno@example.test', resposta.data)


if __name__ == '__main__':
    unittest.main()
