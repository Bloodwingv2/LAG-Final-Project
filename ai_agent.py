import os
import json
import re
from typing import Dict, List, Optional, Tuple
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class FinanceAIAgent:
    """AI agent for natural language finance tracking using Groq API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the AI agent with Groq API.
        
        Args:
            api_key: Groq API key (defaults to GROQ_API_KEY env variable)
        """
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        self.client = Groq(api_key=self.api_key)
        self.conversation_history: List[Dict[str, str]] = []
        self.model = "llama-3.3-70b-versatile"
        
        # System prompt for finance agent
        self.system_prompt = """You are a helpful finance tracking AI assistant. You help users:
1. Track their income and expenses
2. Analyze spending patterns
3. Provide financial insights and recommendations
4. Answer questions about their finances

When users want to add transactions, extract:
- Amount (number)
- Category (e.g., groceries, salary, rent, entertainment)
- Type (income or expense)
- Description (optional)

Respond in a friendly, concise manner. When providing insights, be specific and actionable.
If you need to perform an action (like adding a transaction), format your response with a JSON block:
```json
{
  "action": "add_transaction",
  "amount": 50.0,
  "category": "groceries",
  "type": "expense",
  "description": "Weekly shopping"
}
```

For other queries, just respond naturally."""
    
    def chat(self, user_message: str, context: Optional[Dict] = None) -> str:
        """
        Send a message to the AI and get a response.
        
        Args:
            user_message: User's input message
            context: Optional context (e.g., current balance, recent transactions)
        
        Returns:
            AI's response
        """
        # Add context to the message if provided
        enhanced_message = user_message
        if context:
            context_str = f"\n\nCurrent Context:\n{json.dumps(context, indent=2)}"
            enhanced_message = user_message + context_str
        
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": enhanced_message
        })
        
        # Prepare messages for API call
        messages = [
            {"role": "system", "content": self.system_prompt}
        ] + self.conversation_history
        
        # Call Groq API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=1024
        )
        
        assistant_message = response.choices[0].message.content
        
        # Add assistant response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })
        
        return assistant_message
    
    def extract_transaction(self, response: str) -> Optional[Dict]:
        """
        Extract transaction details from AI response.
        
        Args:
            response: AI's response text
        
        Returns:
            Transaction dictionary if found, None otherwise
        """
        # Look for JSON code block
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_match:
            try:
                transaction_data = json.loads(json_match.group(1))
                if transaction_data.get("action") == "add_transaction":
                    return {
                        "amount": float(transaction_data.get("amount", 0)),
                        "category": transaction_data.get("category", "other"),
                        "type": transaction_data.get("type", "expense"),
                        "description": transaction_data.get("description", "")
                    }
            except json.JSONDecodeError:
                pass
        
        return None
    
    def detect_intent(self, user_message: str) -> str:
        """
        Detect user's intent from their message.
        
        Args:
            user_message: User's input
        
        Returns:
            Intent type: 'add_transaction', 'view_balance', 'view_transactions', 'insights', 'general'
        """
        message_lower = user_message.lower()
        
        # Transaction keywords
        if any(word in message_lower for word in ['spent', 'bought', 'paid', 'purchased', 'add expense', 'add income', 'earned', 'received']):
            return 'add_transaction'
        
        # Balance keywords
        if any(word in message_lower for word in ['balance', 'total', 'how much', 'net worth']):
            return 'view_balance'
        
        # Transaction history keywords
        if any(word in message_lower for word in ['show transactions', 'list transactions', 'history', 'recent']):
            return 'view_transactions'
        
        # Insights keywords
        if any(word in message_lower for word in ['insight', 'analysis', 'pattern', 'spending', 'recommend', 'advice']):
            return 'insights'
        
        return 'general'
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
    
    def get_summary_prompt(self, transactions: List[Dict], balance: Dict) -> str:
        """
        Create a prompt for financial summary.
        
        Args:
            transactions: List of recent transactions
            balance: Balance information
        
        Returns:
            Formatted prompt for AI
        """
        return f"""Please provide a brief financial summary based on this data:

Balance: ${balance['balance']:.2f}
Total Income: ${balance['total_income']:.2f}
Total Expenses: ${balance['total_expenses']:.2f}

Recent Transactions ({len(transactions)}):
{json.dumps(transactions[:10], indent=2)}

Provide insights on spending patterns and recommendations."""
