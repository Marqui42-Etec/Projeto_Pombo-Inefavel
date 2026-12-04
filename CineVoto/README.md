# Qual o melhor filme desse ano?

Pesquisa de cinema de 2026. Cada participante escolhe um dos seis filmes selecionados. A página de resultados mostra votos, porcentagens e empates. A votação começa zerada.

## Executar no Windows

Abra o terminal na pasta que contém app.py. Com Python 3.10 ou superior instalado, execute os comandos em sequência.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

Abra http://127.0.0.1:5000 no navegador. Para encerrar, pressione Ctrl+C.

## Executar no Linux ou macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## Como a pesquisa funciona

O Flask recebe o formulário e grava a escolha em SQLite. Os templates Jinja mostram o resultado da contagem. O arquivo instance/cinema.sqlite3 é criado na primeira execução e conserva os votos quando o servidor reinicia.

Crie uma conta, entre e vote. Use “Sair da conta” para o próximo participante entrar no mesmo navegador. Cada conta mantém um voto e pode alterar sua escolha. Todos devem acessar a mesma instalação para compartilhar a apuração.

Para continuar uma votação SQLite da versão anterior, com o servidor parado, copie seu arquivo instance/cinema.sqlite3 para a pasta instance deste projeto antes de executá-lo. Os votos anônimos continuam no total, mas não podem ser vinculados retroativamente a uma conta. Não publique o banco com dados dos participantes.

O painel administrativo é opcional. Para criar o administrador, defina a variável de ambiente CINE_ADMIN_SENHA antes da primeira inicialização com essa opção. O login é admin@gmail e a senha é a que você definiu. O painel lista os usuários e o último acesso.

As fontes sobre os filmes estão em catalogo.py. A seleção representa seis estreias no Brasil em 2026. Os percentuais usam o total de votos válidos, com arredondamento para uma casa decimal.

Para usar MySQL com PyMySQL, como no capítulo 9 da apostila, siga o arquivo [MYSQL.md](MYSQL.md).

## Organização

- app.py: rotas, autenticação, sessão e votação.
- banco.py: persistência SQLite e MySQL.
- catalogo.py: seleção de filmes e referências.
- templates/: páginas Jinja.
- static/: CSS, JavaScript e recursos visuais.
- tests/: testes de integração com SQLite.

## Testes

Na pasta CineVoto, com as dependências instaladas:

```bash
python -m unittest discover -s tests -v
```

Os testes criam um banco temporário e não alteram o banco da aplicação.

## Recursos visuais

O layout usa os arquivos WebP originais quando presentes em static/projetor.webp e static/posteres/<slug>.webp. As ilustrações SVG de reserva permitem usar o sistema sem esses arquivos. Copie os WebP da versão original para os respectivos caminhos para restaurar a aparência completa. A versão inicial publicada contém o código e os recursos de reserva.

