"""
Database management module for CMMS system.
Handles database initialization, connections, and schema management.
"""

import sqlite3
import os
from pathlib import Path
from typing import Optional, Dict, List, Any
from datetime import datetime
import json


class CMDatabase:
    """CMMS Database Manager"""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file. If None, uses default location.
        """
        if db_path is None:
            # Default to user's home directory
            home_dir = Path.home()
            db_dir = home_dir / '.cmms'
            db_dir.mkdir(exist_ok=True)
            db_path = str(db_dir / 'cmms.db')

        self.db_path = db_path
        self.connection = None
        self.schema_path = Path(__file__).parent / 'schema.sql'

    def connect(self) -> sqlite3.Connection:
        """Establish database connection."""
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row  # Enable column access by name
        return self.connection

    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None

    def initialize_schema(self):
        """Initialize database schema from schema.sql file."""
        if not self.schema_path.exists():
            raise FileNotFoundError(f"Schema file not found: {self.schema_path}")

        with open(self.schema_path, 'r') as f:
            schema_sql = f.read()

        conn = self.connect()
        cursor = conn.cursor()

        # Execute schema (SQLite allows multiple statements)
        cursor.executescript(schema_sql)
        conn.commit()

        print(f"Database schema initialized successfully at: {self.db_path}")

    def execute_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query and return results as list of dictionaries.

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            List of dictionaries representing rows
        """
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(query, params)

        # Convert Row objects to dictionaries
        columns = [description[0] for description in cursor.description]
        results = []
        for row in cursor.fetchall():
            results.append(dict(zip(columns, row)))

        return results

    def execute_update(self, query: str, params: tuple = ()) -> int:
        """
        Execute an INSERT, UPDATE, or DELETE query.

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            Last row ID for INSERT, or number of affected rows
        """
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()

        return cursor.lastrowid if cursor.lastrowid else cursor.rowcount

    def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """
        Execute multiple queries with different parameters.

        Args:
            query: SQL query string
            params_list: List of parameter tuples

        Returns:
            Number of affected rows
        """
        conn = self.connect()
        cursor = conn.cursor()
        cursor.executemany(query, params_list)
        conn.commit()

        return cursor.rowcount

    def backup_database(self, backup_path: Optional[str] = None) -> str:
        """
        Create a backup of the database.

        Args:
            backup_path: Path for backup file. If None, creates timestamped backup.

        Returns:
            Path to backup file
        """
        if backup_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = Path(self.db_path).parent / 'backups'
            backup_dir.mkdir(exist_ok=True)
            backup_path = str(backup_dir / f'cmms_backup_{timestamp}.db')

        conn = self.connect()
        backup_conn = sqlite3.connect(backup_path)

        with backup_conn:
            conn.backup(backup_conn)

        backup_conn.close()
        print(f"Database backed up to: {backup_path}")

        return backup_path

    def get_table_info(self, table_name: str) -> List[Dict[str, Any]]:
        """Get schema information for a table."""
        query = f"PRAGMA table_info({table_name})"
        return self.execute_query(query)

    def get_all_tables(self) -> List[str]:
        """Get list of all tables in the database."""
        query = "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        results = self.execute_query(query)
        return [row['name'] for row in results]

    def vacuum(self):
        """Optimize database by rebuilding it."""
        conn = self.connect()
        conn.execute("VACUUM")
        print("Database optimized successfully")

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Global database instance
_db_instance: Optional[CMDatabase] = None


def get_database(db_path: Optional[str] = None) -> CMDatabase:
    """
    Get global database instance (singleton pattern).

    Args:
        db_path: Path to database file. Only used on first call.

    Returns:
        CMDatabase instance
    """
    global _db_instance

    if _db_instance is None:
        _db_instance = CMDatabase(db_path)

        # Initialize schema if database doesn't exist
        if not os.path.exists(_db_instance.db_path):
            _db_instance.initialize_schema()

    return _db_instance


def reset_database():
    """Reset global database instance (mainly for testing)."""
    global _db_instance
    if _db_instance:
        _db_instance.close()
    _db_instance = None
