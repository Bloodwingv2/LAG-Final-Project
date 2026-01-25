from langchain_core.tools import tool
from typing import Optional
from database import FinanceDatabase
import json

# Helper to interact with DB safely within tools
def get_db():
    return FinanceDatabase()

@tool
def add_transaction(amount: float, category: str, type: str, description: str = "") -> str:
    """
    Add a financial transaction to the database.
    
    Args:
        amount: The numeric value of the transaction (positive number).
        category: The category of the transaction (e.g., 'Food', 'Salary', 'Rent').
        type: The type of transaction, must be either 'income' or 'expense'.
        description: A brief description of the transaction.
        
    Returns:
        A confirmation message including the transaction ID.
    """
    db = get_db()
    try:
        txn_id = db.add_transaction(amount, category, type, description)
        return f"Successfully added {type} of ${amount} for {category}. Transaction ID: {txn_id}"
    except Exception as e:
        return f"Error adding transaction: {str(e)}"
    finally:
        db.close()

@tool
def get_balance() -> str:
    """
    Get the current financial balance, total income, and total expenses.
    
    Returns:
        A JSON string containing balance details.
    """
    db = get_db()
    try:
        balance = db.get_balance()
        return json.dumps(balance, indent=2)
    finally:
        db.close()

@tool
def get_recent_transactions(limit: int = 5) -> str:
    """
    Get a list of the most recent transactions.
    
    Args:
        limit: The number of transactions to retrieve (default is 5).
        
    Returns:
        A formatted string of recent transactions.
    """
    db = get_db()
    try:
        txns = db.get_transactions(limit=limit)
        if not txns:
            return "No recent transactions found."
        
        # Format explicitly for LLM readability
        result = []
        for t in txns:
            result.append(f"ID {t['id']}: {t['date']} - {t['type'].title()} - ${t['amount']} ({t['category']}) - {t['description']}")
        return "\n".join(result)
    finally:
        db.close()

@tool
def get_category_summary() -> str:
    """
    Get a summary of spending and income by category.
    
    Returns:
        A formatted string showing totals per category.
    """
    db = get_db()
    try:
        data = db.get_category_summary()
        if not data:
            return "No data available for summary."
        return json.dumps(data, indent=2)
    finally:
        db.close()
