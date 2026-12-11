import os
import psycopg2
from psycopg2.extras import RealDictCursor

class DatabaseConnection:
    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        dbname: str | None = None,
        user: str | None = None,
        password: str | None = None,
    ):
        self.host = host or os.getenv("DB_HOST", "localhost")
        self.port = port or int(os.getenv("DB_PORT", "5432"))
        self.dbname = dbname or os.getenv("DB_NAME", "gym_tracker")
        self.user = user or os.getenv("DB_USER", "postgres")
        self.password = password if password is not None else os.getenv("DB_PASSWORD")
        self.conn = None

    def connect(self):
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                dbname=self.dbname,
                user=self.user,
                password=self.password,
                cursor_factory=RealDictCursor,
            )
        return self.conn

    def close(self):
        if self.conn is not None and not self.conn.closed:
            self.conn.close()
            self.conn = None

    def __enter__(self):
        return self.connect()

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn is not None and not self.conn.closed:
            if exc_type is not None:
                self.conn.rollback()
            else:
                self.conn.commit()
        self.close()
        return False

def get_connection():
    return DatabaseConnection().connect()
