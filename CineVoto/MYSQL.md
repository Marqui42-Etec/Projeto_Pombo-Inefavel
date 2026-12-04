# Usar MySQL com PyMySQL

O projeto inicia com SQLite. Para usar MySQL no laboratório, instale o MySQL Server 8 e abra um terminal na pasta que contém o arquivo app.py. Com o ambiente virtual ativo, execute:

```
python -m pip install -r requirements-mysql.txt
```

No MySQL Workbench ou no cliente mysql, entre como administrador e crie o banco e o usuário da aplicação. Escolha uma senha própria e use a mesma no terminal.

```sql
CREATE DATABASE cineurna CHARACTER SET utf8mb4;
CREATE USER 'cine_app'@'127.0.0.1' IDENTIFIED BY 'SUBSTITUA_POR_SUA_SENHA';
GRANT CREATE, SELECT, INSERT, UPDATE ON cineurna.* TO 'cine_app'@'127.0.0.1';
```

No PowerShell do Windows, configure o acesso apenas para o terminal atual e inicie o servidor:

```powershell
$env:DB_ENGINE = "mysql"
$env:MYSQL_USER = "cine_app"
$env:MYSQL_PASSWORD = "SUBSTITUA_POR_SUA_SENHA"
python app.py
```

No Linux ou macOS:

```bash
export DB_ENGINE=mysql MYSQL_USER=cine_app
read -rs -p "Senha MySQL: " MYSQL_PASSWORD
echo
export MYSQL_PASSWORD
python app.py
```

Abra http://127.0.0.1:5000 para votar. O app cria as tabelas na primeira execução e usa a chave primária do participante para atualizar um voto anterior. Os padrões são servidor 127.0.0.1, porta 3306 e banco cineurna. Para usar outro servidor, porta ou nome, defina MYSQL_HOST, MYSQL_PORT ou MYSQL_DATABASE no mesmo terminal. Para voltar ao SQLite, defina DB_ENGINE como sqlite e reinicie o servidor. Cada banco mantém seus próprios votos.
