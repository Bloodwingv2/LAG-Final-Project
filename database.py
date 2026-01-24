import sqlite3
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path


class FinanceDatabase:
    """SQLite database manager for finance tracking."""
    
    def __init__(self, db_path: str = "finance.db"):
        """Initialize database connection and create tables if needed."""
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self._connect()
        self._create_tables()
    
    def _connect(self):
        """Establish database connection."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
    
    def _create_tables(self):
        """Create necessary tables if they don't exist."""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                type TEXT NOT NULL CHECK(type IN ('income', 'expense'))
            )
        """)
        self.conn.commit()
    
    def add_transaction(
        self, 
        amount: float, 
        category: str, 
        transaction_type: str,
        description: str = "",
        date: Optional[str] = None
    ) -> int:
        """
        Add a new transaction to the database.
        
        Args:
            amount: Transaction amount (positive number)
            category: Transaction category (e.g., 'groceries', 'salary')
            transaction_type: Either 'income' or 'expense'
            description: Optional description
            date: Optional date (defaults to now)
        
        Returns:
            Transaction ID
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        self.cursor.execute("""
            INSERT INTO transactions (date, category, amount, description, type)
            VALUES (?, ?, ?, ?, ?)
        """, (date, category, amount, description, transaction_type))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_transactions(
        self, 
        limit: Optional[int] = None,
        transaction_type: Optional[str] = None,
        category: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve transactions with optional filters.
        
        Args:
            limit: Maximum number of transactions to return
            transaction_type: Filter by 'income' or 'expense'
            category: Filter by category
        
        Returns:
            List of transaction dictionaries
        """
        query = "SELECT * FROM transactions WHERE 1=1"
        params = []
        
        if transaction_type:
            query += " AND type = ?"
            params.append(transaction_type)
        
        if category:
            query += " AND category = ?"
            params.append(category)
        
        query += " ORDER BY date DESC"
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        self.cursor.execute(query, params)
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_balance(self) -> Dict[str, float]:
        """
        Calculate current balance.
        
        Returns:
            Dictionary with total_income, total_expenses, and balance
        """
        self.cursor.execute("""
            SELECT 
                SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as total_income,
                SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as total_expenses
            FROM transactions
        """)
        row = self.cursor.fetchone()
        
        total_income = row['total_income'] or 0.0
        total_expenses = row['total_expenses'] or 0.0
        
        return {
            'total_income': total_income,
            'total_expenses': total_expenses,
            'balance': total_income - total_expenses
        }
    
    def get_category_summary(self, transaction_type: Optional[str] = None) -> List[Dict]:
        """
        Get spending/income summary by category.
        
        Args:
            transaction_type: Filter by 'income' or 'expense'
        
        Returns:
            List of category summaries with total amounts
        """
        query = """
            SELECT category, type, SUM(amount) as total, COUNT(*) as count
            FROM transactions
        """
        params = []
        
        if transaction_type:
            query += " WHERE type = ?"
            params.append(transaction_type)
        
        query += " GROUP BY category, type ORDER BY total DESC"
        
        self.cursor.execute(query, params)
        return [dict(row) for row in self.cursor.fetchall()]
    
    def delete_transaction(self, transaction_id: int) -> bool:
        """Delete a transaction by ID."""
        self.cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
