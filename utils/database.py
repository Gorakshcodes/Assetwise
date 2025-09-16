"""
Database utility module for APM-AI application
Handles PostgreSQL database connections, queries, and transactions
"""

import os
import psycopg2
import psycopg2.extras
from psycopg2.pool import ThreadedConnectionPool
import logging
from typing import List, Dict, Any, Optional, Tuple
import json
from contextlib import contextmanager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    """
    Database manager class for handling PostgreSQL connections and operations
    """
    
    def __init__(self):
        """Initialize database manager with connection pool"""
        self.connection_pool = None
        self._initialize_connection_pool()
    
    def _initialize_connection_pool(self):
        """Initialize PostgreSQL connection pool"""
        try:
            # Get database connection parameters from environment variables
            database_url = os.getenv('DATABASE_URL')
            
            if database_url:
                # Parse DATABASE_URL if provided
                self.connection_pool = ThreadedConnectionPool(
                    minconn=1,
                    maxconn=20,
                    dsn=database_url
                )
            else:
                # Use individual environment variables
                db_params = {
                    'host': os.getenv('PGHOST', 'localhost'),
                    'port': os.getenv('PGPORT', '5432'),
                    'database': os.getenv('PGDATABASE', 'apm_ai'),
                    'user': os.getenv('PGUSER', 'postgres'),
                    'password': os.getenv('PGPASSWORD', '')
                }
                
                self.connection_pool = ThreadedConnectionPool(
                    minconn=1,
                    maxconn=20,
                    **db_params
                )
            
            logger.info("Database connection pool initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing database connection pool: {str(e)}")
            raise
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections
        
        Yields:
            psycopg2.connection: Database connection
        """
        connection = None
        try:
            if not self.connection_pool:
                self._initialize_connection_pool()
            
            connection = self.connection_pool.getconn()
            
            # Check if connection is still alive
            if connection.closed:
                logger.warning("Got closed connection from pool, discarding and getting new one")
                self.connection_pool.putconn(connection, close=True)
                connection = self.connection_pool.getconn()
            
            # Test connection with a lightweight ping
            try:
                with connection.cursor() as test_cursor:
                    test_cursor.execute('SELECT 1')
                    test_cursor.fetchone()
                    connection.commit()
            except (psycopg2.OperationalError, psycopg2.InterfaceError) as e:
                logger.warning(f"Connection ping failed, discarding and getting new one: {e}")
                self.connection_pool.putconn(connection, close=True)
                connection = self.connection_pool.getconn()
            
            yield connection
            
        except Exception as e:
            if connection and not connection.closed:
                connection.rollback()
            logger.error(f"Database connection error: {str(e)}")
            raise
        finally:
            if connection:
                if connection.closed:
                    self.connection_pool.putconn(connection, close=True)
                else:
                    self.connection_pool.putconn(connection)
    
    def execute_query(self, query: str, params: Optional[Tuple] = None, 
                     return_result: bool = False) -> Optional[List[Dict]]:
        """
        Execute a database query
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            return_result: Whether to return query results
            
        Returns:
            Query results if return_result is True, None otherwise
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute(query, params)
                    
                    if return_result:
                        results = cursor.fetchall()
                        conn.commit()  # Commit after fetching results
                        # Convert RealDictRow to regular dict
                        return [dict(row) for row in results]
                    else:
                        conn.commit()
                        return None
                        
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            raise
    
    def fetch_data(self, query: str, params: Optional[Tuple] = None) -> List[Dict[str, Any]]:
        """
        Fetch data from database
        
        Args:
            query: SQL SELECT query
            params: Query parameters tuple
            
        Returns:
            List of dictionaries containing query results
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute(query, params)
                    results = cursor.fetchall()
                    
                    # Commit the transaction to end it properly
                    conn.commit()
                    
                    # Convert RealDictRow to regular dict and handle JSON serialization
                    processed_results = []
                    for row in results:
                        row_dict = dict(row)
                        
                        # Handle JSON fields
                        for key, value in row_dict.items():
                            if isinstance(value, str):
                                try:
                                    # Try to parse as JSON if it looks like JSON
                                    if value.strip().startswith(('{', '[')):
                                        row_dict[key] = json.loads(value)
                                except (json.JSONDecodeError, ValueError):
                                    # Keep as string if not valid JSON
                                    pass
                        
                        processed_results.append(row_dict)
                    
                    return processed_results
                    
        except Exception as e:
            logger.error(f"Error fetching data: {str(e)}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            raise
    
    def fetch_one(self, query: str, params: Optional[Tuple] = None) -> Optional[Dict[str, Any]]:
        """
        Fetch single row from database
        
        Args:
            query: SQL SELECT query
            params: Query parameters tuple
            
        Returns:
            Dictionary containing single row result or None
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute(query, params)
                    result = cursor.fetchone()
                    
                    # Commit the transaction to end it properly
                    conn.commit()
                    
                    if result:
                        row_dict = dict(result)
                        
                        # Handle JSON fields
                        for key, value in row_dict.items():
                            if isinstance(value, str):
                                try:
                                    if value.strip().startswith(('{', '[')):
                                        row_dict[key] = json.loads(value)
                                except (json.JSONDecodeError, ValueError):
                                    pass
                        
                        return row_dict
                    
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching single row: {str(e)}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            raise
    
    def count_records(self, query: str, params: Optional[Tuple] = None) -> int:
        """
        Count records matching query
        
        Args:
            query: SQL COUNT query
            params: Query parameters tuple
            
        Returns:
            Number of matching records
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, params)
                    result = cursor.fetchone()
                    conn.commit()  # Commit to end transaction
                    return result[0] if result else 0
                    
        except Exception as e:
            logger.error(f"Error counting records: {str(e)}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            raise
    
    def execute_transaction(self, queries: List[Tuple[str, Optional[Tuple]]]) -> bool:
        """
        Execute multiple queries in a transaction
        
        Args:
            queries: List of tuples containing (query, params)
            
        Returns:
            True if transaction successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    for query, params in queries:
                        cursor.execute(query, params)
                    
                    conn.commit()
                    return True
                    
        except Exception as e:
            logger.error(f"Error executing transaction: {str(e)}")
            raise
    
    def insert_record(self, table_name: str, data: Dict[str, Any], 
                     return_id: bool = False) -> Optional[int]:
        """
        Insert a record into the specified table
        
        Args:
            table_name: Name of the table
            data: Dictionary of column names and values
            return_id: Whether to return the inserted record ID
            
        Returns:
            Inserted record ID if return_id is True, None otherwise
        """
        try:
            columns = list(data.keys())
            placeholders = ['%s'] * len(columns)
            values = list(data.values())
            
            # Handle JSON serialization for dict/list values
            processed_values = []
            for value in values:
                if isinstance(value, (dict, list)):
                    processed_values.append(json.dumps(value))
                else:
                    processed_values.append(value)
            
            query = f"""
            INSERT INTO {table_name} ({', '.join(columns)})
            VALUES ({', '.join(placeholders)})
            """
            
            if return_id:
                query += " RETURNING id"
                result = self.execute_query(query, tuple(processed_values), return_result=True)
                return result[0]['id'] if result else None
            else:
                self.execute_query(query, tuple(processed_values))
                return None
                
        except Exception as e:
            logger.error(f"Error inserting record into {table_name}: {str(e)}")
            logger.error(f"Data: {data}")
            raise
    
    def update_record(self, table_name: str, record_id: int, data: Dict[str, Any]) -> bool:
        """
        Update a record in the specified table
        
        Args:
            table_name: Name of the table
            record_id: ID of the record to update
            data: Dictionary of column names and values to update
            
        Returns:
            True if update successful, False otherwise
        """
        try:
            set_clauses = []
            values = []
            
            for column, value in data.items():
                set_clauses.append(f"{column} = %s")
                if isinstance(value, (dict, list)):
                    values.append(json.dumps(value))
                else:
                    values.append(value)
            
            values.append(record_id)
            
            query = f"""
            UPDATE {table_name} 
            SET {', '.join(set_clauses)}, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """
            
            self.execute_query(query, tuple(values))
            return True
            
        except Exception as e:
            logger.error(f"Error updating record in {table_name}: {str(e)}")
            logger.error(f"Record ID: {record_id}, Data: {data}")
            raise
    
    def delete_record(self, table_name: str, record_id: int) -> bool:
        """
        Delete a record from the specified table
        
        Args:
            table_name: Name of the table
            record_id: ID of the record to delete
            
        Returns:
            True if deletion successful, False otherwise
        """
        try:
            query = f"DELETE FROM {table_name} WHERE id = %s"
            self.execute_query(query, (record_id,))
            return True
            
        except Exception as e:
            logger.error(f"Error deleting record from {table_name}: {str(e)}")
            logger.error(f"Record ID: {record_id}")
            raise
    
    def table_exists(self, table_name: str) -> bool:
        """
        Check if a table exists in the database
        
        Args:
            table_name: Name of the table to check
            
        Returns:
            True if table exists, False otherwise
        """
        try:
            query = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = %s
            )
            """
            
            result = self.fetch_one(query, (table_name,))
            return result['exists'] if result else False
            
        except Exception as e:
            logger.error(f"Error checking if table {table_name} exists: {str(e)}")
            return False
    
    def get_table_columns(self, table_name: str) -> List[str]:
        """
        Get column names for a table
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of column names
        """
        try:
            query = """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_schema = 'public' 
            AND table_name = %s
            ORDER BY ordinal_position
            """
            
            results = self.fetch_data(query, (table_name,))
            return [row['column_name'] for row in results]
            
        except Exception as e:
            logger.error(f"Error getting columns for table {table_name}: {str(e)}")
            return []
    
    def execute_bulk_insert(self, table_name: str, data_list: List[Dict[str, Any]]) -> bool:
        """
        Execute bulk insert operation
        
        Args:
            table_name: Name of the table
            data_list: List of dictionaries containing data to insert
            
        Returns:
            True if bulk insert successful, False otherwise
        """
        if not data_list:
            return True
        
        try:
            # Get columns from first record
            columns = list(data_list[0].keys())
            placeholders = ['%s'] * len(columns)
            
            query = f"""
            INSERT INTO {table_name} ({', '.join(columns)})
            VALUES ({', '.join(placeholders)})
            """
            
            # Prepare values for bulk insert
            values_list = []
            for data in data_list:
                values = []
                for col in columns:
                    value = data.get(col)
                    if isinstance(value, (dict, list)):
                        values.append(json.dumps(value))
                    else:
                        values.append(value)
                values_list.append(tuple(values))
            
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.executemany(query, values_list)
                    conn.commit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error executing bulk insert into {table_name}: {str(e)}")
            raise
    
    def close_pool(self):
        """Close the connection pool"""
        try:
            if self.connection_pool:
                self.connection_pool.closeall()
                logger.info("Database connection pool closed")
        except Exception as e:
            logger.error(f"Error closing connection pool: {str(e)}")
    
    def __del__(self):
        """Destructor to ensure connection pool is closed"""
        self.close_pool()

# Create a global database manager instance
_db_manager = None

def get_database_manager() -> DatabaseManager:
    """
    Get the global database manager instance
    
    Returns:
        DatabaseManager instance
    """
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager

def test_database_connection() -> bool:
    """
    Test database connection
    
    Returns:
        True if connection successful, False otherwise
    """
    try:
        db_manager = get_database_manager()
        result = db_manager.fetch_one("SELECT 1 as test")
        return result is not None and result.get('test') == 1
    except Exception as e:
        logger.error(f"Database connection test failed: {str(e)}")
        return False

def init_database_if_needed():
    """
    Initialize database tables if they don't exist
    """
    try:
        from database.init_db import initialize_database
        db_manager = get_database_manager()
        
        # Check if equipment table exists (as a proxy for database initialization)
        if not db_manager.table_exists('equipment'):
            logger.info("Database tables not found, initializing...")
            initialize_database(db_manager)
        else:
            logger.info("Database tables already exist")
            
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise
