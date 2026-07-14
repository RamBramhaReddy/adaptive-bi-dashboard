import pandas as pd
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine.base import Engine
from typing import List, Dict, Any, Optional

# Global engine reference
_engine: Optional[Engine] = None

def connect(host: str, port: int, user: str, password: str, database: str) -> bool:
    """
    Creates a global SQLAlchemy engine with connection pooling and tests it.
    Uses PyMySQL as the driver.
    """
    global _engine
    # connection string format: mysql+pymysql://user:password@host:port/database
    conn_str = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"
    
    _engine = create_engine(
        conn_str,
        pool_size=5,
        pool_recycle=3600,
        pool_pre_ping=True
    )
    
    # Test connection
    try:
        with _engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        _engine = None
        raise Exception(f"Database connection failed: {str(e)}")

def get_engine() -> Engine:
    if _engine is None:
        raise Exception("Database engine not initialized. Call connect() first.")
    return _engine

def list_tables() -> List[str]:
    """Returns a list of all table names in the database."""
    engine = get_engine()
    inspector = inspect(engine)
    return inspector.get_table_names()

def get_foreign_keys(table_name: str) -> List[Dict[str, Any]]:
    """
    Returns REAL foreign keys for a table.
    Format from SQLAlchemy inspector:
    [{'name': 'fk_name', 'constrained_columns': ['col'], 'referred_schema': None, 'referred_table': 'ref_table', 'referred_columns': ['ref_col'], 'options': {}}]
    """
    engine = get_engine()
    inspector = inspect(engine)
    return inspector.get_foreign_keys(table_name)

def fetch_table(table_name: str, limit: int = 150000) -> pd.DataFrame:
    """
    Fetches a table into a pandas DataFrame, with a hard limit to prevent memory exhaustion.
    """
    engine = get_engine()
    query = f"SELECT * FROM `{table_name}` LIMIT {limit}"
    df = pd.read_sql(query, engine)
    return df

def fetch_multiple_tables(table_names: List[str], limit: int = 150000) -> Dict[str, pd.DataFrame]:
    """
    Fetches multiple tables and returns a dictionary mapping table name to its DataFrame.
    """
    datasets = {}
    for table in table_names:
        datasets[table] = fetch_table(table, limit=limit)
    return datasets

def fetch_query(query: str) -> pd.DataFrame:
    """
    Executes a raw SQL query and returns the results as a DataFrame.
    Useful for full-table aggregations.
    """
    engine = get_engine()
    return pd.read_sql(query, engine)

def get_table_total_rows(table_name: str) -> int:
    """Gets the exact row count of a table."""
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM `{table_name}`"))
        return result.scalar()
