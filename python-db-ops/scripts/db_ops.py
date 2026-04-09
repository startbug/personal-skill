#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用数据库操作 CLI 工具
支持 MySQL、PostgreSQL 和 SQLite 数据库
支持连接别名管理，可从配置文件加载连接信息
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple


# 连接配置文件路径
CONNECTIONS_FILE = Path.home() / ".qoder" / "db-connections.json"


def print_table(headers: List[str], rows: List[Tuple]):
    """格式化打印表格"""
    if not rows:
        print("查询结果为空")
        return
    
    # 计算每列最大宽度
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))
    
    # 打印表头
    header_line = " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print("-" * len(header_line))
    
    # 打印数据行
    for row in rows:
        print(" | ".join(str(cell).ljust(col_widths[i]) for i, cell in enumerate(row)))
    
    print(f"\n共 {len(rows)} 条记录")


class ConnectionManager:
    """连接别名管理类"""
    
    def __init__(self, config_path: Path = CONNECTIONS_FILE):
        self.config_path = config_path
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not self.config_path.exists():
            return {"connections": []}
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"警告: 无法读取配置文件 {self.config_path}: {e}")
            return {"connections": []}
    
    def _save_config(self, config: Dict[str, Any]):
        """保存配置文件"""
        # 确保目录存在
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    
    def load_connections(self) -> List[Dict[str, Any]]:
        """加载所有连接配置"""
        config = self._load_config()
        return config.get("connections", [])
    
    def get_connection(self, alias: str) -> Optional[Dict[str, Any]]:
        """根据别名获取连接信息"""
        connections = self.load_connections()
        for conn in connections:
            if conn.get("alias") == alias:
                return conn
        return None
    
    def save_connection(self, alias: str, db_type: str, host: str, port: int,
                       user: str, password: str, database: str,
                       description: str = "", ssl: bool = False, charset: str = "utf8mb4") -> bool:
        """保存连接配置"""
        config = self._load_config()
        connections = config.get("connections", [])
        
        # 检查是否已存在同名别名
        existing_index = None
        for i, conn in enumerate(connections):
            if conn.get("alias") == alias:
                existing_index = i
                break
        
        new_connection = {
            "alias": alias,
            "description": description,
            "db_type": db_type,
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": charset,
            "ssl": ssl
        }
        
        if existing_index is not None:
            connections[existing_index] = new_connection
            print(f"连接 '{alias}' 已更新")
        else:
            connections.append(new_connection)
            print(f"连接 '{alias}' 已保存")
        
        config["connections"] = connections
        self._save_config(config)
        return True
    
    def remove_connection(self, alias: str) -> bool:
        """删除连接配置"""
        config = self._load_config()
        connections = config.get("connections", [])
        
        new_connections = [c for c in connections if c.get("alias") != alias]
        
        if len(new_connections) == len(connections):
            print(f"错误: 未找到别名 '{alias}'")
            return False
        
        config["connections"] = new_connections
        self._save_config(config)
        print(f"连接 '{alias}' 已删除")
        return True
    
    def list_connections(self):
        """列出所有连接"""
        connections = self.load_connections()
        if not connections:
            print("没有保存的连接")
            return
        
        print("已保存的数据库连接:\n")
        for conn in connections:
            # 兼容旧格式：如果没有 db_type 字段，默认为 mysql
            db_type = conn.get('db_type') or conn.get('type') or 'mysql'
            print(f"  别名: {conn.get('alias')}")
            print(f"    描述: {conn.get('description', '-')}")
            print(f"    类型: {db_type}")
            print(f"    主机: {conn.get('host')}:{conn.get('port')}")
            print(f"    数据库: {conn.get('database')}")
            print(f"    用户: {conn.get('user')}")
            print(f"    SSL: {'是' if conn.get('ssl') else '否'}")
            print()


class DatabaseConnection:
    """数据库连接基类"""
    
    def __init__(self, db_type: str, host: str, port: int, user: str, 
                 password: str, database: str, ssl: bool = False, charset: str = "utf8mb4"):
        self.db_type = db_type
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.ssl = ssl
        self.charset = charset
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """建立数据库连接"""
        try:
            if self.db_type == 'mysql':
                import pymysql
                import ssl as ssl_module
                
                connect_kwargs = {
                    'host': self.host,
                    'port': self.port,
                    'user': self.user,
                    'password': self.password,
                    'database': self.database if self.database else None,
                    'charset': self.charset,
                    'cursorclass': pymysql.cursors.DictCursor
                }
                
                # 如果需要 SSL 连接
                if self.ssl:
                    # 使用 ssl=True 启用 SSL，不验证证书
                    connect_kwargs['ssl'] = {'ssl_check_hostname': False}
                
                self.conn = pymysql.connect(**connect_kwargs)
                self.cursor = self.conn.cursor()
                
            elif self.db_type == 'postgresql':
                import psycopg2
                self.conn = psycopg2.connect(
                    host=self.host,
                    port=self.port,
                    user=self.user,
                    password=self.password,
                    dbname=self.database if self.database else 'postgres'
                )
                self.cursor = self.conn.cursor()
            elif self.db_type == 'sqlite':
                import sqlite3
                self.conn = sqlite3.connect(self.database)
                self.conn.row_factory = sqlite3.Row
                self.cursor = self.conn.cursor()
            else:
                raise ValueError(f"不支持的数据库类型: {self.db_type}")
        except ImportError as e:
            print(f"错误: 缺少必要的依赖包 - {e}")
            print(f"请安装: pip install {'pymysql' if self.db_type == 'mysql' else 'psycopg2-binary'}")
            sys.exit(1)
        except Exception as e:
            print(f"数据库连接失败: {e}")
            sys.exit(1)
    
    def close(self):
        """关闭连接"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
    
    def execute(self, sql: str, params: tuple = ()) -> Tuple[List[str], List[Tuple]]:
        """执行 SQL 语句"""
        try:
            self.cursor.execute(sql, params)
            
            # 获取列名
            if self.db_type == 'sqlite':
                headers = [description[0] for description in self.cursor.description] if self.cursor.description else []
            else:
                headers = [desc[0] for desc in self.cursor.description] if self.cursor.description else []
            
            # 获取结果
            rows = self.cursor.fetchall()
            
            # 转换结果格式
            if self.db_type == 'mysql':
                rows = [tuple(row.values()) for row in rows]
            elif self.db_type == 'sqlite':
                rows = [tuple(row) for row in rows]
            
            return headers, rows
        except Exception as e:
            print(f"执行 SQL 失败: {e}")
            raise
    
    def commit(self):
        """提交事务"""
        self.conn.commit()
    
    def get_row_count(self) -> int:
        """获取影响的行数"""
        return self.cursor.rowcount


class DatabaseManager:
    """数据库管理类"""
    
    def __init__(self, db_type: str, host: str, port: int, user: str, 
                 password: str, database: str, ssl: bool = False, charset: str = "utf8mb4"):
        self.db_type = db_type
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.ssl = ssl
        self.charset = charset
    
    def _get_connection(self, use_db: bool = True) -> DatabaseConnection:
        """获取数据库连接"""
        db_name = self.database if use_db else None
        conn = DatabaseConnection(self.db_type, self.host, self.port, self.user, 
                                  self.password, db_name, self.ssl, self.charset)
        conn.connect()
        return conn
    
    def create_database(self, name: str):
        """创建数据库"""
        if self.db_type == 'sqlite':
            # SQLite 直接连接文件即可创建
            conn = sqlite3.connect(name)
            conn.close()
            print(f"SQLite 数据库文件已创建: {name}")
            return
        
        conn = self._get_connection(use_db=False)
        try:
            if self.db_type == 'mysql':
                conn.cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            elif self.db_type == 'postgresql':
                # PostgreSQL 需要先检查数据库是否存在
                conn.cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
                if not conn.cursor.fetchone():
                    conn.cursor.execute(f'CREATE DATABASE "{name}"')
            conn.commit()
            print(f"数据库 '{name}' 创建成功")
        except Exception as e:
            print(f"创建数据库失败: {e}")
        finally:
            conn.close()
    
    def drop_database(self, name: str):
        """删除数据库"""
        if self.db_type == 'sqlite':
            if os.path.exists(name):
                os.remove(name)
                print(f"SQLite 数据库文件已删除: {name}")
            else:
                print(f"数据库文件不存在: {name}")
            return
        
        conn = self._get_connection(use_db=False)
        try:
            if self.db_type == 'mysql':
                conn.cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")
            elif self.db_type == 'postgresql':
                conn.cursor.execute(f'DROP DATABASE IF EXISTS "{name}"')
            conn.commit()
            print(f"数据库 '{name}' 删除成功")
        except Exception as e:
            print(f"删除数据库失败: {e}")
        finally:
            conn.close()
    
    def create_table(self, sql: str):
        """创建表"""
        conn = self._get_connection()
        try:
            conn.cursor.execute(sql)
            conn.commit()
            print("表创建成功")
        except Exception as e:
            print(f"创建表失败: {e}")
        finally:
            conn.close()
    
    def drop_table(self, table: str):
        """删除表"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                conn.cursor.execute(f"DROP TABLE IF EXISTS `{table}`")
            else:
                conn.cursor.execute(f'DROP TABLE IF EXISTS "{table}"')
            conn.commit()
            print(f"表 '{table}' 删除成功")
        except Exception as e:
            print(f"删除表失败: {e}")
        finally:
            conn.close()
    
    def show_tables(self):
        """显示所有表"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                headers, rows = conn.execute("SHOW TABLES")
            elif self.db_type == 'postgresql':
                headers, rows = conn.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
                )
            elif self.db_type == 'sqlite':
                headers, rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            
            if rows:
                print(f"数据库 '{self.database}' 中的表:")
                for i, row in enumerate(rows, 1):
                    print(f"  {i}. {row[0]}")
            else:
                print("数据库中没有表")
        except Exception as e:
            print(f"获取表列表失败: {e}")
        finally:
            conn.close()
    
    def desc_table(self, table: str):
        """查看表结构"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                headers, rows = conn.execute(f"DESCRIBE `{table}`")
                print_table(headers, rows)
            elif self.db_type == 'postgresql':
                headers, rows = conn.execute(f"""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_name = %s
                    ORDER BY ordinal_position
                """, (table,))
                print_table(['Column', 'Type', 'Nullable', 'Default'], rows)
            elif self.db_type == 'sqlite':
                headers, rows = conn.execute(f"PRAGMA table_info({table})")
                print_table(['CID', 'Name', 'Type', 'NotNull', 'Default', 'PK'], rows)
        except Exception as e:
            print(f"获取表结构失败: {e}")
        finally:
            conn.close()
    
    def insert(self, table: str, data: Dict[str, Any]):
        """插入数据"""
        conn = self._get_connection()
        try:
            columns = list(data.keys())
            values = list(data.values())
            
            if self.db_type == 'mysql':
                col_str = ', '.join(f'`{c}`' for c in columns)
                placeholder = ', '.join(['%s'] * len(values))
                sql = f"INSERT INTO `{table}` ({col_str}) VALUES ({placeholder})"
            elif self.db_type == 'postgresql':
                col_str = ', '.join(f'"{c}"' for c in columns)
                placeholder = ', '.join(['%s'] * len(values))
                sql = f'INSERT INTO "{table}" ({col_str}) VALUES ({placeholder})'
            else:  # sqlite
                col_str = ', '.join(columns)
                placeholder = ', '.join(['?'] * len(values))
                sql = f"INSERT INTO {table} ({col_str}) VALUES ({placeholder})"
            
            conn.cursor.execute(sql, values)
            conn.commit()
            print(f"插入成功，影响行数: {conn.get_row_count()}")
        except Exception as e:
            print(f"插入数据失败: {e}")
        finally:
            conn.close()
    
    def select(self, table: str, columns: str = "*", where: Optional[str] = None):
        """查询数据"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                sql = f"SELECT {columns} FROM `{table}`"
            elif self.db_type == 'postgresql':
                sql = f'SELECT {columns} FROM "{table}"'
            else:
                sql = f"SELECT {columns} FROM {table}"
            
            if where:
                sql += f" WHERE {where}"
            
            headers, rows = conn.execute(sql)
            print_table(headers, rows)
        except Exception as e:
            print(f"查询数据失败: {e}")
        finally:
            conn.close()
    
    def update(self, table: str, set_data: Dict[str, Any], where: str):
        """更新数据"""
        conn = self._get_connection()
        try:
            set_clause = ', '.join(f"{k} = %s" if self.db_type != 'sqlite' else f"{k} = ?" 
                                   for k in set_data.keys())
            values = list(set_data.values())
            
            if self.db_type == 'mysql':
                sql = f"UPDATE `{table}` SET {set_clause} WHERE {where}"
            elif self.db_type == 'postgresql':
                sql = f'UPDATE "{table}" SET {set_clause} WHERE {where}'
            else:
                sql = f"UPDATE {table} SET {set_clause} WHERE {where}"
            
            conn.cursor.execute(sql, values)
            conn.commit()
            print(f"更新成功，影响行数: {conn.get_row_count()}")
        except Exception as e:
            print(f"更新数据失败: {e}")
        finally:
            conn.close()
    
    def delete(self, table: str, where: str):
        """删除数据"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                sql = f"DELETE FROM `{table}` WHERE {where}"
            elif self.db_type == 'postgresql':
                sql = f'DELETE FROM "{table}" WHERE {where}'
            else:
                sql = f"DELETE FROM {table} WHERE {where}"
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"删除成功，影响行数: {conn.get_row_count()}")
        except Exception as e:
            print(f"删除数据失败: {e}")
        finally:
            conn.close()
    
    def execute(self, sql: str):
        """执行任意 SQL"""
        conn = self._get_connection()
        try:
            headers, rows = conn.execute(sql)
            if headers:
                print_table(headers, rows)
            else:
                conn.commit()
                print(f"执行成功，影响行数: {conn.get_row_count()}")
        except Exception as e:
            print(f"执行 SQL 失败: {e}")
        finally:
            conn.close()
    
    def execute_file(self, file_path: str):
        """执行 SQL 文件"""
        if not os.path.exists(file_path):
            print(f"文件不存在: {file_path}")
            return
        
        with open(file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        conn = self._get_connection()
        try:
            # 分割多条 SQL 语句
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]
            
            for statement in statements:
                try:
                    conn.cursor.execute(statement)
                    print(f"执行: {statement[:50]}...")
                except Exception as e:
                    print(f"执行语句失败: {e}")
            
            conn.commit()
            print("SQL 文件执行完成")
        except Exception as e:
            print(f"执行 SQL 文件失败: {e}")
        finally:
            conn.close()
    
    def add_column(self, table: str, name: str, definition: str, after: Optional[str] = None):
        """添加字段"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                sql = f"ALTER TABLE `{table}` ADD COLUMN `{name}` {definition}"
                if after:
                    sql += f" AFTER `{after}`"
            elif self.db_type == 'postgresql':
                sql = f'ALTER TABLE "{table}" ADD COLUMN "{name}" {definition}'
            elif self.db_type == 'sqlite':
                sql = f'ALTER TABLE "{table}" ADD COLUMN "{name}" {definition}'
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"字段 '{name}' 添加成功")
        except Exception as e:
            print(f"添加字段失败: {e}")
        finally:
            conn.close()
    
    def drop_column(self, table: str, name: str):
        """删除字段"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                sql = f"ALTER TABLE `{table}` DROP COLUMN `{name}`"
            elif self.db_type == 'postgresql':
                sql = f'ALTER TABLE "{table}" DROP COLUMN "{name}"'
            elif self.db_type == 'sqlite':
                # SQLite 3.35.0+ 支持 DROP COLUMN
                sql = f'ALTER TABLE "{table}" DROP COLUMN "{name}"'
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"字段 '{name}' 删除成功")
        except Exception as e:
            if self.db_type == 'sqlite':
                print(f"删除字段失败: {e}")
                print("提示: SQLite 3.35.0+ 才支持 DROP COLUMN，低版本需要重建表")
            else:
                print(f"删除字段失败: {e}")
        finally:
            conn.close()
    
    def modify_column(self, table: str, name: str, definition: str):
        """修改字段"""
        if self.db_type == 'sqlite':
            print("错误: SQLite 不支持直接修改字段定义")
            print("提示: 请使用以下步骤:")
            print("  1. 创建新表结构")
            print("  2. 复制数据到新表")
            print("  3. 删除旧表")
            print("  4. 重命名新表")
            return
        
        
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                sql = f"ALTER TABLE `{table}` MODIFY COLUMN `{name}` {definition}"
            elif self.db_type == 'postgresql':
                # PostgreSQL 需要分别处理类型和其他属性
                sql = f'ALTER TABLE "{table}" ALTER COLUMN "{name}" TYPE {definition.split()[0]}'
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"字段 '{name}' 修改成功")
        except Exception as e:
            print(f"修改字段失败: {e}")
        finally:
            conn.close()
    
    def rename_column(self, table: str, name: str, new_name: str):
        """重命名字段"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                # MySQL 8.0+ 支持 RENAME COLUMN
                sql = f"ALTER TABLE `{table}` RENAME COLUMN `{name}` TO `{new_name}`"
            elif self.db_type == 'postgresql':
                sql = f'ALTER TABLE "{table}" RENAME COLUMN "{name}" TO "{new_name}"'
            elif self.db_type == 'sqlite':
                # SQLite 3.25.0+ 支持 RENAME COLUMN
                sql = f'ALTER TABLE "{table}" RENAME COLUMN "{name}" TO "{new_name}"'
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"字段 '{name}' 已重命名为 '{new_name}'")
        except Exception as e:
            if self.db_type == 'sqlite':
                print(f"重命名字段失败: {e}")
                print("提示: SQLite 3.25.0+ 才支持 RENAME COLUMN")
            elif self.db_type == 'mysql':
                print(f"重命名字段失败: {e}")
                print("提示: MySQL 8.0+ 才支持 RENAME COLUMN，旧版本请使用 CHANGE COLUMN")
            else:
                print(f"重命名字段失败: {e}")
        finally:
            conn.close()
    
    def add_index(self, table: str, name: str, columns: str, unique: bool = False):
        """添加索引"""
        conn = self._get_connection()
        try:
            unique_str = "UNIQUE " if unique else ""
            cols = [c.strip() for c in columns.split(',')]
            
            if self.db_type == 'mysql':
                col_str = ', '.join(f'`{c}`' for c in cols)
                sql = f"CREATE {unique_str}INDEX `{name}` ON `{table}` ({col_str})"
            elif self.db_type == 'postgresql':
                col_str = ', '.join(f'"{c}"' for c in cols)
                sql = f'CREATE {unique_str}INDEX "{name}" ON "{table}" ({col_str})'
            elif self.db_type == 'sqlite':
                col_str = ', '.join(f'"{c}"' for c in cols)
                sql = f'CREATE {unique_str}INDEX "{name}" ON "{table}" ({col_str})'
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"索引 '{name}' 添加成功")
        except Exception as e:
            print(f"添加索引失败: {e}")
        finally:
            conn.close()
    
    def drop_index(self, table: str, name: str):
        """删除索引"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                sql = f"DROP INDEX `{name}` ON `{table}`"
            elif self.db_type == 'postgresql':
                sql = f'DROP INDEX "{name}"'
            elif self.db_type == 'sqlite':
                sql = f'DROP INDEX "{name}"'
            
            conn.cursor.execute(sql)
            conn.commit()
            print(f"索引 '{name}' 删除成功")
        except Exception as e:
            print(f"删除索引失败: {e}")
        finally:
            conn.close()
    
    def show_indexes(self, table: str):
        """查看表索引"""
        conn = self._get_connection()
        try:
            if self.db_type == 'mysql':
                headers, rows = conn.execute(f"SHOW INDEX FROM `{table}`")
                print_table(headers, rows)
            elif self.db_type == 'postgresql':
                headers, rows = conn.execute(f"""
                    SELECT indexname, indexdef
                    FROM pg_indexes
                    WHERE tablename = %s
                """, (table,))
                print_table(['Index Name', 'Definition'], rows)
            elif self.db_type == 'sqlite':
                headers, rows = conn.execute(f"PRAGMA index_list({table})")
                # 获取索引详细信息
                if rows:
                    print(f"表 '{table}' 的索引:")
                    for row in rows:
                        idx_name = row[1]
                        is_unique = "唯一" if row[2] else "非唯一"
                        # 获取索引列
                        _, idx_cols = conn.execute(f"PRAGMA index_info({idx_name})")
                        cols = ', '.join([col[2] for col in idx_cols]) if idx_cols else '-'
                        print(f"  {idx_name}: [{cols}] ({is_unique})")
                else:
                    print(f"表 '{table}' 没有索引")
        except Exception as e:
            print(f"查看索引失败: {e}")
        finally:
            conn.close()


def main():
    parser = argparse.ArgumentParser(description='通用数据库操作工具')
    
    # 连接参数
    parser.add_argument('--db-type', required=False, choices=['mysql', 'postgresql', 'sqlite'],
                        help='数据库类型')
    parser.add_argument('--alias', help='使用已保存的连接别名')
    parser.add_argument('--host', default='localhost', help='主机地址')
    parser.add_argument('--port', type=int, help='端口')
    parser.add_argument('--user', help='用户名')
    parser.add_argument('--password', help='密码')
    parser.add_argument('--database', help='数据库名（SQLite 时为文件路径）')
    parser.add_argument('--ssl', action='store_true', help='启用 SSL 连接')
    parser.add_argument('--charset', default='utf8mb4', help='字符集')
    
    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # save-connection
    save_conn_parser = subparsers.add_parser('save-connection', help='保存连接信息到配置文件')
    save_conn_parser.add_argument('--alias', required=True, help='连接别名')
    save_conn_parser.add_argument('--description', default='', help='连接描述')
    
    # list-connections
    subparsers.add_parser('list-connections', help='列出所有已保存的连接')
    
    # remove-connection
    remove_conn_parser = subparsers.add_parser('remove-connection', help='删除已保存的连接')
    remove_conn_parser.add_argument('--alias', required=True, help='要删除的连接别名')
    
    # create-db
    create_db_parser = subparsers.add_parser('create-db', help='创建数据库')
    create_db_parser.add_argument('--name', help='数据库名称（MySQL/PostgreSQL）')
    
    # drop-db
    drop_db_parser = subparsers.add_parser('drop-db', help='删除数据库')
    drop_db_parser.add_argument('--name', help='数据库名称（MySQL/PostgreSQL）')
    
    # create-table
    create_table_parser = subparsers.add_parser('create-table', help='创建表')
    create_table_parser.add_argument('--sql', required=True, help='CREATE TABLE SQL 语句')
    
    # drop-table
    drop_table_parser = subparsers.add_parser('drop-table', help='删除表')
    drop_table_parser.add_argument('--table', required=True, help='表名')
    
    # show-tables
    subparsers.add_parser('show-tables', help='显示所有表')
    
    # desc-table
    desc_table_parser = subparsers.add_parser('desc-table', help='查看表结构')
    desc_table_parser.add_argument('--table', required=True, help='表名')
    
    # insert
    insert_parser = subparsers.add_parser('insert', help='插入数据')
    insert_parser.add_argument('--table', required=True, help='表名')
    insert_parser.add_argument('--data', required=True, help='JSON 格式的数据')
    
    # select
    select_parser = subparsers.add_parser('select', help='查询数据')
    select_parser.add_argument('--table', required=True, help='表名')
    select_parser.add_argument('--columns', default='*', help='列名（逗号分隔）')
    select_parser.add_argument('--where', help='WHERE 条件')
    
    # update
    update_parser = subparsers.add_parser('update', help='更新数据')
    update_parser.add_argument('--table', required=True, help='表名')
    update_parser.add_argument('--set', required=True, help='JSON 格式的更新数据')
    update_parser.add_argument('--where', required=True, help='WHERE 条件')
    
    # delete
    delete_parser = subparsers.add_parser('delete', help='删除数据')
    delete_parser.add_argument('--table', required=True, help='表名')
    delete_parser.add_argument('--where', required=True, help='WHERE 条件')
    
    # execute
    execute_parser = subparsers.add_parser('execute', help='执行任意 SQL')
    execute_parser.add_argument('--sql', required=True, help='SQL 语句')
    
    # execute-file
    execute_file_parser = subparsers.add_parser('execute-file', help='执行 SQL 文件')
    execute_file_parser.add_argument('--file', required=True, help='SQL 文件路径')
    
    # add-column
    add_column_parser = subparsers.add_parser('add-column', help='添加字段')
    add_column_parser.add_argument('--table', required=True, help='表名')
    add_column_parser.add_argument('--name', required=True, help='字段名')
    add_column_parser.add_argument('--definition', required=True, help='字段定义（如 VARCHAR(100) NOT NULL DEFAULT \'\'）')
    add_column_parser.add_argument('--after', help='在哪个字段后面添加（仅 MySQL 支持）')
    
    # drop-column
    drop_column_parser = subparsers.add_parser('drop-column', help='删除字段')
    drop_column_parser.add_argument('--table', required=True, help='表名')
    drop_column_parser.add_argument('--name', required=True, help='字段名')
    
    # modify-column
    modify_column_parser = subparsers.add_parser('modify-column', help='修改字段')
    modify_column_parser.add_argument('--table', required=True, help='表名')
    modify_column_parser.add_argument('--name', required=True, help='字段名')
    modify_column_parser.add_argument('--definition', required=True, help='新的字段定义')
    
    # rename-column
    rename_column_parser = subparsers.add_parser('rename-column', help='重命名字段')
    rename_column_parser.add_argument('--table', required=True, help='表名')
    rename_column_parser.add_argument('--name', required=True, help='原字段名')
    rename_column_parser.add_argument('--new-name', required=True, help='新字段名')
    
    # add-index
    add_index_parser = subparsers.add_parser('add-index', help='添加索引')
    add_index_parser.add_argument('--table', required=True, help='表名')
    add_index_parser.add_argument('--name', required=True, help='索引名')
    add_index_parser.add_argument('--columns', required=True, help='列名（逗号分隔）')
    add_index_parser.add_argument('--unique', action='store_true', help='是否为唯一索引')
    
    # drop-index
    drop_index_parser = subparsers.add_parser('drop-index', help='删除索引')
    drop_index_parser.add_argument('--table', required=True, help='表名')
    drop_index_parser.add_argument('--name', required=True, help='索引名')
    
    # show-indexes
    show_indexes_parser = subparsers.add_parser('show-indexes', help='查看表索引')
    show_indexes_parser.add_argument('--table', required=True, help='表名')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # 处理连接别名管理命令（不需要数据库连接）
    conn_manager = ConnectionManager()
    
    if args.command == 'list-connections':
        conn_manager.list_connections()
        return
    
    if args.command == 'remove-connection':
        conn_manager.remove_connection(args.alias)
        return
    
    # 处理 save-connection 命令
    if args.command == 'save-connection':
        if not args.db_type:
            print("错误: save-connection 需要提供 --db-type 参数")
            sys.exit(1)
        
        # 设置默认端口
        port = args.port
        if port is None:
            if args.db_type == 'mysql':
                port = 3306
            elif args.db_type == 'postgresql':
                port = 5432
        
        conn_manager.save_connection(
            alias=args.alias,
            db_type=args.db_type,
            host=args.host,
            port=port,
            user=args.user or '',
            password=args.password or '',
            database=args.database or '',
            description=args.description,
            ssl=args.ssl,
            charset=args.charset
        )
        return
    
    # 对于其他命令，需要建立数据库连接
    # 检查是否使用别名
    db_type = args.db_type
    host = args.host
    port = args.port
    user = args.user
    password = args.password
    database = args.database
    ssl = args.ssl
    charset = args.charset
    
    # 注意：save-connection 和 remove-connection 的 alias 是通过子命令参数获取的
    # 而全局的 --alias 参数用于指定连接别名
    global_alias = getattr(args, 'alias', None)
    
    if global_alias:
        # 从配置文件加载连接信息
        conn_info = conn_manager.get_connection(global_alias)
        if not conn_info:
            print(f"错误: 未找到别名 '{global_alias}'")
            print("使用 list-connections 命令查看可用的连接")
            sys.exit(1)
        
        # 用配置文件的值覆盖参数
        # 兼容旧格式：如果没有 db_type 字段，默认为 mysql
        db_type = conn_info.get('db_type') or conn_info.get('type') or 'mysql'
        host = conn_info.get('host', 'localhost')
        port = conn_info.get('port')
        user = conn_info.get('user')
        password = conn_info.get('password')
        database = conn_info.get('database')
        ssl = conn_info.get('ssl', False)
        charset = conn_info.get('charset', 'utf8mb4')
        
        print(f"使用连接别名: {global_alias}")
    
    # 验证必要的连接参数
    if not db_type:
        print("错误: 需要指定 --db-type 或 --alias 参数")
        print("使用 --alias <别名> 使用已保存的连接")
        print("使用 list-connections 命令查看可用的连接")
        sys.exit(1)
    
    # 设置默认端口
    if port is None:
        if db_type == 'mysql':
            port = 3306
        elif db_type == 'postgresql':
            port = 5432
    
    # SQLite 特殊处理
    if db_type == 'sqlite':
        if not database:
            print("错误: SQLite 需要指定 --database 参数（文件路径）")
            sys.exit(1)
        # SQLite 不需要 host, user, password
        host = user = password = ''
    else:
        if not user:
            print("错误: 需要指定 --user 参数")
            sys.exit(1)
    
    # 创建管理器
    db = DatabaseManager(db_type, host, port, user, password, database, ssl, charset)
    
    # 执行命令
    if args.command == 'create-db':
        if db_type == 'sqlite':
            db.create_database(database)
        elif args.name:
            db.create_database(args.name)
        else:
            print("错误: 需要指定 --name 参数")
    
    elif args.command == 'drop-db':
        if db_type == 'sqlite':
            db.drop_database(database)
        elif args.name:
            db.drop_database(args.name)
        else:
            print("错误: 需要指定 --name 参数")
    
    elif args.command == 'create-table':
        db.create_table(args.sql)
    
    elif args.command == 'drop-table':
        db.drop_table(args.table)
    
    elif args.command == 'show-tables':
        db.show_tables()
    
    elif args.command == 'desc-table':
        db.desc_table(args.table)
    
    elif args.command == 'insert':
        try:
            data = json.loads(args.data)
            db.insert(args.table, data)
        except json.JSONDecodeError as e:
            print(f"JSON 解析错误: {e}")
    
    elif args.command == 'select':
        db.select(args.table, args.columns, args.where)
    
    elif args.command == 'update':
        try:
            set_data = json.loads(args.set)
            db.update(args.table, set_data, args.where)
        except json.JSONDecodeError as e:
            print(f"JSON 解析错误: {e}")
    
    elif args.command == 'delete':
        db.delete(args.table, args.where)
    
    elif args.command == 'execute':
        db.execute(args.sql)
    
    elif args.command == 'execute-file':
        db.execute_file(args.file)
    
    elif args.command == 'add-column':
        db.add_column(args.table, args.name, args.definition, args.after)
    
    elif args.command == 'drop-column':
        db.drop_column(args.table, args.name)
    
    elif args.command == 'modify-column':
        db.modify_column(args.table, args.name, args.definition)
    
    elif args.command == 'rename-column':
        db.rename_column(args.table, args.name, args.new_name)
    
    elif args.command == 'add-index':
        db.add_index(args.table, args.name, args.columns, args.unique)
    
    elif args.command == 'drop-index':
        db.drop_index(args.table, args.name)
    
    elif args.command == 'show-indexes':
        db.show_indexes(args.table)


if __name__ == '__main__':
    main()

