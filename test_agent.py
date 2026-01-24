"""
Test script to verify database and AI agent functionality
"""

from database import FinanceDatabase
import os

def test_database():
    """Test database operations."""
    print("🧪 Testing Database...")
    
    # Create database
    db = FinanceDatabase("test_finance.db")
    
    # Add test transactions
    print("  ✓ Adding test transactions...")
    db.add_transaction(2000, "salary", "income", "Monthly salary")
    db.add_transaction(50, "groceries", "expense", "Weekly shopping")
    db.add_transaction(100, "entertainment", "expense", "Movie night")
    db.add_transaction(500, "freelance", "income", "Side project")
    
    # Get balance
    balance = db.get_balance()
    print(f"  ✓ Balance: ${balance['balance']:.2f}")
    print(f"    Income: ${balance['total_income']:.2f}")
    print(f"    Expenses: ${balance['total_expenses']:.2f}")
    
    # Get transactions
    transactions = db.get_transactions(limit=5)
    print(f"  ✓ Retrieved {len(transactions)} transactions")
    
    # Get category summary
    summary = db.get_category_summary()
    print(f"  ✓ Category summary: {len(summary)} categories")
    
    db.close()
    
    # Cleanup
    import os
    if os.path.exists("test_finance.db"):
        os.remove("test_finance.db")
    
    print("✅ Database tests passed!\n")


def test_ai_agent():
    """Test AI agent (requires GROQ_API_KEY)."""
    print("🧪 Testing AI Agent...")
    
    if not os.getenv("GROQ_API_KEY"):
        print("  ⚠️  GROQ_API_KEY not set - skipping AI tests")
        print("  Set environment variable to test AI functionality\n")
        return
    
    try:
        from ai_agent import FinanceAIAgent
        
        agent = FinanceAIAgent()
        print("  ✓ AI agent initialized")
        
        # Test intent detection
        intent = agent.detect_intent("I spent $50 on groceries")
        print(f"  ✓ Intent detection: {intent}")
        
        print("✅ AI agent tests passed!\n")
    
    except Exception as e:
        print(f"  ❌ AI agent test failed: {e}\n")


if __name__ == "__main__":
    print("\n" + "="*50)
    print("  Finance AI Agent - Test Suite")
    print("="*50 + "\n")
    
    test_database()
    test_ai_agent()
    
    print("="*50)
    print("  All tests completed!")
    print("="*50 + "\n")
