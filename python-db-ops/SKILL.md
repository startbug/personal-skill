---
name: python-db-ops
description: Operate databases via Python scripts, supporting MySQL, PostgreSQL, and SQLite. Perform creating databases, creating tables, CRUD operations (insert, select, update, delete), and executing arbitrary SQL statements or SQL files. Use when the user asks to create a database, create a table, query data, insert/update/delete records, execute SQL, or perform any database operation using Python.
---

# python-db-ops

## 触发场景

- 用户要求创建数据库或表
- 用户需要执行增删改查操作
- 用户想执行 SQL 语句或 SQL 文件
- User needs to view table structures or list all tables
- 用户想通过别名快速连接数据库
- 用户提到之前保存的数据库连接别名

## Supported Database Types

| Database  | Driver           | Notes                          |
|-----------|------------------|--------------------------------|
| MySQL     | pymysql          | Requires MySQL server running  |
| PostgreSQL| psycopg2-binary  | Requires PostgreSQL server     |
| SQLite    | sqlite3 (builtin)| File-based, no server needed   |

## Dependencies Installation

Before using this skill, install the required Python packages:

```bash
# Install MySQL driver
pip install pymysql

# Install PostgreSQL driver
pip install psycopg2-binary

# SQLite is included in Python standard library, no installation needed
```

## Connection Parameters

| Parameter  | Description                              | Default       |
|------------|------------------------------------------|---------------|
| `--alias`  | 使用已保存的连接别名                      | None          |
| `--db-type`| Database type (mysql/postgresql/sqlite)  | None          |
| `--host`   | Host address                             | localhost     |
| `--port`   | Port number                              | 3306/5432     |
| `--user`   | Username                                 | None          |
| `--password`| Password                                | None          |
| `--database`| Database name (file path for SQLite)    | None          |
| `--ssl`    | Enable SSL connection                    | False         |
| `--charset`| Character set                            | utf8mb4       |

**注意**: `--alias` 和 `--db-type` 二选一。如果指定了 `--alias`，则从配置文件加载连接信息，无需提供其他连接参数。

## 连接别名管理

配置文件位置: `~/.qoder/db-connections.json`

### 保存连接

首次使用时，提供完整参数并保存为别名：

```bash
python scripts/db_ops.py --db-type mysql --host gateway01.ap-southeast-1.prod.aws.tidbcloud.com --port 4000 --user 2aKGCxWVfqofg2r.root --password d76hxk8M1VLUQstM --database auto_diagram --ssl save-connection --alias auto-diagram --description "TiDB Cloud - auto_diagram 数据库"
```

### 使用别名连接

后续使用时，通过别名快速连接：

```bash
# 显示所有表
python scripts/db_ops.py --alias auto-diagram show-tables

# 查询数据
python scripts/db_ops.py --alias auto-diagram select --table users

# 执行 SQL
python scripts/db_ops.py --alias auto-diagram execute --sql "SELECT * FROM orders LIMIT 10"

# 查看表结构
python scripts/db_ops.py --alias auto-diagram desc-table --table users
```

### 列出所有保存的连接

```bash
python scripts/db_ops.py list-connections
```

### 删除连接

```bash
python scripts/db_ops.py remove-connection --alias auto-diagram
```

## Agent 操作指南

**重要**: 以下规则供 Agent 遵循，确保用户体验最佳：

### 首次连接时的处理

当用户首次提供完整的数据库连接信息时：
1. 执行完用户的操作请求后
2. **主动**询问用户是否保存此连接
3. 如果用户同意，使用 `save-connection` 命令保存连接，建议使用有意义的别名

示例：
```
用户: 帮我连接到 MySQL 数据库，host=xxx, port=3306, user=root, password=xxx, database=mydb，查看所有表

Agent 执行:
1. python scripts/db_ops.py --db-type mysql --host xxx ... show-tables
2. 询问用户: "是否保存此连接以便后续快速使用？建议别名: mydb"
3. 如果同意: python scripts/db_ops.py --db-type mysql ... save-connection --alias mydb
```

### 用户提到别名时的处理

当用户说"连接 xxx 数据库"或提到一个已知的别名时：
1. 先用 `list-connections` 确认别名存在
2. 如果存在，直接使用 `--alias` 参数执行操作
3. 如果不存在，提示用户可用连接列表

示例：
```
用户: 帮我查看 auto-diagram 数据库的所有表

Agent 执行:
1. python scripts/db_ops.py list-connections  (确认别名存在)
2. python scripts/db_ops.py --alias auto-diagram show-tables
```

### 用户未指定连接时的处理

当用户只说"查看表"等操作而未指定连接时：
1. 用 `list-connections` 列出可用连接
2. 让用户选择使用哪个连接

示例：
```
用户: 帮我查看数据库里有哪些表

Agent 执行:
1. python scripts/db_ops.py list-connections
2. 输出: "当前保存的连接有: auto-diagram, mydb, testdb。请选择要使用的连接。"
```

## Usage Examples

### 1. Create Database

```bash
# MySQL
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 create-db --name testdb

# PostgreSQL
python scripts/db_ops.py --db-type postgresql --host localhost --user postgres --password 123456 create-db --name testdb

# SQLite (creates file)
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite create-db
```

### 2. Drop Database

```bash
# MySQL
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 drop-db --name testdb

# PostgreSQL
python scripts/db_ops.py --db-type postgresql --host localhost --user postgres --password 123456 drop-db --name testdb
```

### 3. Create Table

```bash
# Direct SQL
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb create-table --sql "CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100), email VARCHAR(200))"

# From SQL file
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb execute-file --file schema.sql

# Using alias
python scripts/db_ops.py --alias mydb create-table --sql "CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100), email VARCHAR(200))"
```

### 4. Show All Tables

```bash
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb show-tables

# Using alias
python scripts/db_ops.py --alias mydb show-tables
```

### 5. Describe Table Structure

```bash
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb desc-table --table users

# Using alias
python scripts/db_ops.py --alias mydb desc-table --table users
```

### 6. Add Column

```bash
# MySQL
python scripts/db_ops.py --alias mydb add-column --table users --name age --definition "INT DEFAULT 0"

# MySQL with AFTER clause
python scripts/db_ops.py --alias mydb add-column --table users --name phone --definition "VARCHAR(20)" --after name

# PostgreSQL
python scripts/db_ops.py --alias mydb add-column --table users --name age --definition "INTEGER DEFAULT 0"

# SQLite
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite add-column --table users --name age --definition "INTEGER DEFAULT 0"
```

### 7. Drop Column

```bash
# MySQL
python scripts/db_ops.py --alias mydb drop-column --table users --name age

# PostgreSQL
python scripts/db_ops.py --alias mydb drop-column --table users --name age

# SQLite (requires SQLite 3.35.0+)
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite drop-column --table users --name age
```

### 8. Modify Column

```bash
# MySQL
python scripts/db_ops.py --alias mydb modify-column --table users --name email --definition "VARCHAR(500) NOT NULL"

# PostgreSQL
python scripts/db_ops.py --alias mydb modify-column --table users --name email --definition "VARCHAR(500)"
```

**注意**: SQLite 不支持直接修改字段定义，需要重建表。

### 9. Rename Column

```bash
# MySQL (requires MySQL 8.0+)
python scripts/db_ops.py --alias mydb rename-column --table users --name email --new-name email_address

# PostgreSQL
python scripts/db_ops.py --alias mydb rename-column --table users --name email --new-name email_address

# SQLite (requires SQLite 3.25.0+)
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite rename-column --table users --name email --new-name email_address
```

### 10. Add Index

```bash
# 普通索引
python scripts/db_ops.py --alias mydb add-index --table users --name idx_email --columns email

# 唯一索引
python scripts/db_ops.py --alias mydb add-index --table users --name idx_email_unique --columns email --unique

# 复合索引
python scripts/db_ops.py --alias mydb add-index --table users --name idx_name_email --columns "name,email"
```

### 11. Drop Index

```bash
# MySQL
python scripts/db_ops.py --alias mydb drop-index --table users --name idx_email

# PostgreSQL / SQLite
python scripts/db_ops.py --alias mydb drop-index --table users --name idx_email
```

### 12. Show Indexes

```bash
# MySQL
python scripts/db_ops.py --alias mydb show-indexes --table users

# PostgreSQL
python scripts/db_ops.py --alias mydb show-indexes --table users

# SQLite
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite show-indexes --table users
```

### 13. Insert Data

```bash
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb insert --table users --data '{"name": "Alice", "email": "alice@example.com"}'

# Using alias
python scripts/db_ops.py --alias mydb insert --table users --data '{"name": "Alice", "email": "alice@example.com"}'
```

### 14. Query Data

```bash
# Query all
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb select --table users

# Query with condition
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb select --table users --where "name='Alice'"

# Query specific columns
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb select --table users --columns "name,email"

# Using alias
python scripts/db_ops.py --alias mydb select --table users --where "name='Alice'"
```

### 15. Update Data

```bash
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb update --table users --set '{"email": "newalice@example.com"}' --where "name='Alice'"

# Using alias
python scripts/db_ops.py --alias mydb update --table users --set '{"email": "newalice@example.com"}' --where "name='Alice'"
```

### 16. Delete Data

```bash
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb delete --table users --where "name='Alice'"

# Using alias
python scripts/db_ops.py --alias mydb delete --table users --where "name='Alice'"
```

### 17. Execute SQL

```bash
# Single SQL
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb execute --sql "SELECT COUNT(*) FROM users"

# SQL file
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb execute-file --file script.sql

# Using alias
python scripts/db_ops.py --alias mydb execute --sql "SELECT COUNT(*) FROM users"
```

### 18. Drop Table

```bash
python scripts/db_ops.py --db-type mysql --host localhost --user root --password 123456 --database testdb drop-table --table users

# Using alias
python scripts/db_ops.py --alias mydb drop-table --table users
```

## SQLite Examples

```bash
# Create table
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite create-table --sql "CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, price REAL)"

# Insert
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite insert --table items --data '{"name": "Book", "price": 29.99}'

# Query
python scripts/db_ops.py --db-type sqlite --database ./mydb.sqlite select --table items
```

## PostgreSQL Examples

```bash
# Show tables
python scripts/db_ops.py --db-type postgresql --host localhost --user postgres --password 123456 --database testdb show-tables

# Create table
python scripts/db_ops.py --db-type postgresql --host localhost --user postgres --password 123456 --database testdb create-table --sql "CREATE TABLE products (id SERIAL PRIMARY KEY, name VARCHAR(200), price DECIMAL(10,2))"
```

## 表结构修改兼容性说明

| 操作 | MySQL | PostgreSQL | SQLite |
|------|-------|------------|--------|
| ADD COLUMN | ✅ 支持 | ✅ 支持 | ✅ 支持 |
| DROP COLUMN | ✅ 支持 | ✅ 支持 | ⚠️ 3.35.0+ |
| MODIFY COLUMN | ✅ 支持 | ✅ 支持 | ❌ 不支持 |
| RENAME COLUMN | ✅ 8.0+ | ✅ 支持 | ⚠️ 3.25.0+ |
| ADD INDEX | ✅ 支持 | ✅ 支持 | ✅ 支持 |
| DROP INDEX | ✅ 支持 | ✅ 支持 | ✅ 支持 |

**注意事项**:
- SQLite 的 DROP COLUMN 需要 3.35.0+ 版本，低版本需要重建表
- SQLite 不支持 MODIFY COLUMN，需要通过重建表实现
- MySQL 的 RENAME COLUMN 需要 8.0+ 版本，旧版本需使用 CHANGE COLUMN
- SQLite 的 RENAME COLUMN 需要 3.25.0+ 版本

## Notes

- For SQLite, `--database` parameter specifies the file path
- JSON data format is required for insert and update operations
- Use single quotes around JSON data in command line
- WHERE clause should be valid SQL syntax
- SSL connections are supported for MySQL (use `--ssl` flag)
- When using `--alias`, all connection parameters are loaded from the saved configuration
