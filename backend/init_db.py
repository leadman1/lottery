#!/usr/bin/env python3
"""
数据库初始化脚本

用法:
    # 使用默认配置（SQLite）
    python init_db.py

    # 指定数据库类型
    python init_db.py --type sqlite
    python init_db.py --type postgresql

    # 重置数据库（危险！）
    python init_db.py --reset

    # 仅检查状态
    python init_db.py --check

    # 导出结构到 SQL 文件
    python init_db.py --export-schema
"""

import argparse
import os
import sys
import sqlite3
from pathlib import Path

# 添加 backend 目录到 Python 路径
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import create_engine, inspect, text
from app.config import settings
from app.database import Base, engine
from app.models import *  # 导入所有模型


def get_db_type(url: str) -> str:
    """从数据库 URL 判断类型"""
    if url.startswith("sqlite"):
        return "sqlite"
    elif url.startswith("postgresql"):
        return "postgresql"
    else:
        return "unknown"


def check_database_status() -> dict:
    """Check database status"""
    db_type = get_db_type(settings.DATABASE_URL)
    result = {
        "type": db_type,
        "url": settings.DATABASE_URL,
        "exists": False,
        "tables": [],
        "message": ""
    }

    try:
        if db_type == "sqlite":
            db_path = settings.DATABASE_URL.replace("sqlite:///", "")
            result["exists"] = os.path.exists(db_path)

            if result["exists"]:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                result["tables"] = [row[0] for row in cursor.fetchall()]
                conn.close()
                result["message"] = f"Database exists, {len(result['tables'])} tables"

        elif db_type == "postgresql":
            inspector = inspect(engine)
            result["tables"] = inspector.get_table_names()
            result["exists"] = len(result["tables"]) > 0
            result["message"] = f"Database connected, {len(result['tables'])} tables"

    except Exception as e:
        result["message"] = f"Check failed: {str(e)}"

    return result


def init_sqlite():
    """Initialize SQLite database"""
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    db_file = Path(db_path)

    # Ensure directory exists
    db_file.parent.mkdir(parents=True, exist_ok=True)

    print(f"[DB Path] {db_file.absolute()}")

    if db_file.exists():
        response = input("WARNING: Database exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("[CANCELLED]")
            return False

        # Delete old database
        db_file.unlink()
        print("[DELETED] Old database removed")

    # Import and execute SQLite init script
    init_sql_path = backend_dir / "database" / "init_sqlite.sql"
    if init_sql_path.exists():
        print(f"[SCRIPT] Using: {init_sql_path}")
        conn = sqlite3.connect(str(db_file))
        with open(init_sql_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
        conn.close()
        print("[OK] SQLite init script executed")
    else:
        # Use SQLAlchemy auto-create tables
        print("[TABLES] Using SQLAlchemy auto-create")
        Base.metadata.create_all(bind=engine)
        print("[OK] Tables created")

    return True


def init_postgresql():
    """Initialize PostgreSQL database"""
    print("[INIT] Initializing PostgreSQL database...")

    # First try to connect and create database (if not exists)
    db_name = settings.DATABASE_URL.split("/")[-1].split("?")[0]

    # Create base connection URL (without database name)
    base_url = "/".join(settings.DATABASE_URL.split("/")[:-1]) + "/postgres"

    try:
        temp_engine = create_engine(base_url)
        with temp_engine.connect() as conn:
            # Check if database exists
            result = conn.execute(text(
                f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'"
            ))
            if not result.fetchone():
                print(f"[CREATE] Creating database: {db_name}")
                conn.execute(text(f"CREATE DATABASE {db_name}"))
                conn.commit()
                print("[OK] Database created")
            else:
                print(f"[INFO] Database {db_name} already exists")
        temp_engine.dispose()
    except Exception as e:
        print(f"[WARN] Cannot auto-create database. Please create manually: {str(e)}")
        print(f"       Run: psql -U postgres -c \"CREATE DATABASE {db_name};\"")

    # Use SQLAlchemy to create table structure
    print("[TABLES] Creating table structure...")
    Base.metadata.create_all(bind=engine)
    print("[OK] Table structure created")

    return True


def reset_database():
    """Reset database (delete all tables)"""
    db_type = get_db_type(settings.DATABASE_URL)

    print("WARNING: This will delete all table structures and data!")
    response = input("Continue? (Type 'YES' to confirm): ")

    if response != "YES":
        print("[CANCELLED]")
        return False

    print("[DELETING] All tables...")

    if db_type == "sqlite":
        db_path = settings.DATABASE_URL.replace("sqlite:///", "")
        if os.path.exists(db_path):
            os.remove(db_path)
            print(f"[OK] Deleted: {db_path}")
    elif db_type == "postgresql":
        # Delete all tables
        with engine.connect() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
            conn.commit()

    print("[OK] Database reset")
    return True


def export_schema():
    """Export database schema to SQL file"""
    db_type = get_db_type(settings.DATABASE_URL)
    output_path = backend_dir / "database" / f"schema_export_{db_type}.sql"

    print(f"[EXPORT] Exporting {db_type} schema to: {output_path}")

    # Use SQLAlchemy to inspect all models
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    sql_lines = [
        f"-- Database schema export ({db_type})",
        f"-- Export time: {__import__('datetime').datetime.now().isoformat()}",
        "",
    ]

    for table_name in tables:
        columns = inspector.get_columns(table_name)
        pk_constraint = inspector.get_pk_constraint(table_name)
        fk_constraints = inspector.get_foreign_keys(table_name)

        if db_type == "sqlite":
            sql_lines.append(f"CREATE TABLE IF NOT EXISTS {table_name} (")

            col_defs = []
            for col in columns:
                col_type = str(col['type'])
                nullable = "" if col['nullable'] else " NOT NULL"
                default = f" DEFAULT {col.get('default')}" if col.get('default') else ""
                col_defs.append(f"    {col['name']} {col_type}{nullable}{default}")

            pk_cols = pk_constraint.get('constrained_columns', [])
            if pk_cols:
                col_defs.append(f"    PRIMARY KEY ({', '.join(pk_cols)})")

            for fk in fk_constraints:
                col_defs.append(
                    f"    FOREIGN KEY ({fk['constrained_columns']}) "
                    f"REFERENCES {fk['referred_table']}({fk['referred_columns']})"
                )

            sql_lines.append(",\n".join(col_defs))
            sql_lines.append(");\n")

        elif db_type == "postgresql":
            sql_lines.append(f"CREATE TABLE IF NOT EXISTS {table_name} (")
            sql_lines.append("    -- TODO: Define columns")
            sql_lines.append(");\n")

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(sql_lines))

    print(f"[OK] Export complete")
    return True


def print_status(status):
    """Print database status"""
    db_type = status.get('type', 'unknown')
    exists = 'Yes' if status.get('exists') else 'No'
    table_count = len(status.get('tables', []))
    tables = status.get('tables', [])
    message = status.get('message', '')

    print(f"[Database Status]")
    print(f"  Type: {db_type}")
    print(f"  URL: {status.get('url', 'N/A')}")
    print(f"  Exists: {exists}")
    print(f"  Tables: {table_count}")
    if tables:
        display_tables = tables[:10]
        print(f"  List: {', '.join(display_tables)}")
        if len(tables) > 10:
            print(f"         ... and {len(tables) - 10} more")
    print(f"  Message: {message}")


def main():
    parser = argparse.ArgumentParser(
        description="Football Prediction System - Database Init Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python init_db.py                 # Init with default config
  python init_db.py --check         # Check database status
  python init_db.py --type postgresql  # Use PostgreSQL
  python init_db.py --reset         # Reset database (dangerous!)
  python init_db.py --export-schema # Export schema
        """
    )

    parser.add_argument(
        "--type", "-t",
        choices=["sqlite", "postgresql"],
        help="Specify database type"
    )

    parser.add_argument(
        "--check", "-c",
        action="store_true",
        help="Check database status only"
    )

    parser.add_argument(
        "--reset", "-r",
        action="store_true",
        help="Reset database (delete all tables)"
    )

    parser.add_argument(
        "--export-schema", "-e",
        action="store_true",
        help="Export database schema to SQL file"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show verbose output"
    )

    args = parser.parse_args()

    print("=" * 60)
    print("Football Prediction System - Database Init Tool")
    print("=" * 60)

    # Check mode
    if args.check:
        print("\n[Database Status Check]")
        status = check_database_status()
        print_status(status)
        return

    # Export mode
    if args.export_schema:
        export_schema()
        return

    # Reset mode
    if args.reset:
        reset_database()
        return

    # Init based on type
    db_type = args.type or get_db_type(settings.DATABASE_URL)

    print(f"\n[Database Type] {db_type}")
    print(f"[Connection URL] {settings.DATABASE_URL}")

    if db_type == "sqlite":
        success = init_sqlite()
    elif db_type == "postgresql":
        success = init_postgresql()
    else:
        print(f"[ERROR] Unsupported database type: {db_type}")
        return

    if success:
        print("\n" + "=" * 60)
        print("[SUCCESS] Database initialized!")
        print("=" * 60)

        # Show final status
        print("\n[Final Status]")
        status = check_database_status()
        print_status(status)


if __name__ == "__main__":
    main()

