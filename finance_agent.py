#!/usr/bin/env python3
"""
Finance AI Agent - Modern CLI for AI-powered finance tracking
"""

import sys
import os
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.spinner import Spinner
from rich.live import Live
from rich.text import Text
from rich.markdown import Markdown
from rich import box
from datetime import datetime
import time
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from database import FinanceDatabase
from ai_agent import FinanceAIAgent


def setup_api_key():
    """Check for API key and prompt user to save it if not found."""
    api_key = os.getenv("GROQ_API_KEY")
    
    if api_key:
        return api_key
    
    # API key not found, prompt user
    console = Console()
    
    console.print("\n[yellow]⚠️  GROQ_API_KEY not found![/yellow]\n")
    console.print("[dim]You need a Groq API key to use this application.[/dim]")
    console.print("[dim]Get one free at: https://console.groq.com[/dim]\n")
    
    api_key = Prompt.ask("[cyan]Enter your Groq API key[/cyan]", password=True)
    
    if not api_key.strip():
        console.print("[red]No API key provided. Exiting...[/red]")
        sys.exit(1)
    
    # Ask if user wants to save to .env file
    save_to_env = Prompt.ask(
        "[cyan]Save API key to .env file for future use?[/cyan]",
        choices=["y", "n"],
        default="y"
    )
    
    if save_to_env.lower() == "y":
        env_path = Path(".env")
        
        # Read existing .env content if it exists
        existing_content = ""
        if env_path.exists():
            existing_content = env_path.read_text()
        
        # Check if GROQ_API_KEY already exists in file
        if "GROQ_API_KEY" in existing_content:
            # Update existing key
            lines = existing_content.split("\n")
            updated_lines = []
            for line in lines:
                if line.startswith("GROQ_API_KEY"):
                    updated_lines.append(f"GROQ_API_KEY={api_key}")
                else:
                    updated_lines.append(line)
            env_path.write_text("\n".join(updated_lines))
        else:
            # Append new key
            with open(env_path, "a") as f:
                if existing_content and not existing_content.endswith("\n"):
                    f.write("\n")
                f.write(f"GROQ_API_KEY={api_key}\n")
        
        console.print("[green]✅ API key saved to .env file![/green]\n")
    
    # Set in current environment
    os.environ["GROQ_API_KEY"] = api_key
    return api_key


class FinanceAgentCLI:
    """Modern CLI interface for Finance AI Agent."""
    
    def __init__(self):
        """Initialize the CLI application."""
        self.console = Console()
        self.db = FinanceDatabase()
        
        # Setup API key (will prompt if not found)
        setup_api_key()
        
        try:
            self.ai = FinanceAIAgent()
        except Exception as e:
            self.console.print(f"[bold red]Error initializing AI agent:[/bold red] {e}")
            sys.exit(1)
        
        self.running = True
    
    def display_header(self):
        """Display beautiful header with gradient effect."""
        header_text = Text()
        header_text.append("💰 ", style="bold yellow")
        header_text.append("Finance AI Agent", style="bold cyan")
        header_text.append(" 💰", style="bold yellow")
        
        panel = Panel(
            header_text,
            border_style="bright_blue",
            box=box.DOUBLE,
            subtitle="[dim]Your AI-powered finance companion[/dim]"
        )
        self.console.print(panel)
        self.console.print()
    
    def display_balance(self):
        """Display current balance in a beautiful panel."""
        balance = self.db.get_balance()
        
        # Create balance display
        balance_text = Text()
        balance_text.append(f"💵 Balance: ", style="bold white")
        
        balance_value = balance['balance']
        balance_color = "green" if balance_value >= 0 else "red"
        balance_text.append(f"${balance_value:,.2f}\n", style=f"bold {balance_color}")
        
        balance_text.append(f"📈 Income: ", style="bold white")
        balance_text.append(f"${balance['total_income']:,.2f}\n", style="green")
        
        balance_text.append(f"📉 Expenses: ", style="bold white")
        balance_text.append(f"${balance['total_expenses']:,.2f}", style="red")
        
        panel = Panel(
            balance_text,
            border_style="cyan",
            box=box.ROUNDED,
            title="[bold]Financial Overview[/bold]"
        )
        self.console.print(panel)
        self.console.print()
    
    def display_transactions(self, limit: int = 10):
        """Display recent transactions in a table."""
        transactions = self.db.get_transactions(limit=limit)
        
        if not transactions:
            self.console.print("[yellow]No transactions found.[/yellow]\n")
            return
        
        table = Table(
            title=f"📊 Recent Transactions (Last {min(limit, len(transactions))})",
            box=box.ROUNDED,
            border_style="cyan"
        )
        
        table.add_column("ID", style="dim", width=6)
        table.add_column("Date", style="cyan", width=18)
        table.add_column("Category", style="magenta")
        table.add_column("Amount", justify="right")
        table.add_column("Type", justify="center")
        table.add_column("Description", style="dim")
        
        for txn in transactions:
            amount_color = "green" if txn['type'] == 'income' else "red"
            type_emoji = "📈" if txn['type'] == 'income' else "📉"
            
            table.add_row(
                str(txn['id']),
                txn['date'],
                txn['category'],
                f"[{amount_color}]${txn['amount']:,.2f}[/{amount_color}]",
                f"{type_emoji} {txn['type']}",
                txn['description'] or "-"
            )
        
        self.console.print(table)
        self.console.print()
    
    def display_category_summary(self):
        """Display spending by category."""
        categories = self.db.get_category_summary()
        
        if not categories:
            self.console.print("[yellow]No transactions to summarize.[/yellow]\n")
            return
        
        table = Table(
            title="📈 Category Summary",
            box=box.ROUNDED,
            border_style="cyan"
        )
        
        table.add_column("Category", style="magenta")
        table.add_column("Type", justify="center")
        table.add_column("Total", justify="right")
        table.add_column("Count", justify="center", style="dim")
        
        for cat in categories:
            amount_color = "green" if cat['type'] == 'income' else "red"
            type_emoji = "📈" if cat['type'] == 'income' else "📉"
            
            table.add_row(
                cat['category'],
                f"{type_emoji} {cat['type']}",
                f"[{amount_color}]${cat['total']:,.2f}[/{amount_color}]",
                str(cat['count'])
            )
        
        self.console.print(table)
        self.console.print()
    
    def process_ai_response(self, user_input: str):
        """Process user input with AI and handle actions."""
        # Get context for AI
        balance = self.db.get_balance()
        recent_txns = self.db.get_transactions(limit=5)
        
        context = {
            "balance": balance,
            "recent_transactions": recent_txns
        }
        
        # Show spinner while AI processes
        with self.console.status("[bold cyan]🤖 AI thinking...", spinner="dots") as status:
            response = self.ai.chat(user_input, context)
        
        # Check if AI wants to add a transaction
        transaction = self.ai.extract_transaction(response)
        
        if transaction:
            # Add transaction to database
            txn_id = self.db.add_transaction(
                amount=transaction['amount'],
                category=transaction['category'],
                transaction_type=transaction['type'],
                description=transaction['description']
            )
            
            # Show success message
            type_emoji = "📈" if transaction['type'] == 'income' else "📉"
            amount_color = "green" if transaction['type'] == 'income' else "red"
            
            success_text = Text()
            success_text.append("✅ Transaction added!\n\n", style="bold green")
            success_text.append(f"{type_emoji} ", style="bold")
            success_text.append(f"${transaction['amount']:,.2f}", style=f"bold {amount_color}")
            success_text.append(f" - {transaction['category']}\n", style="bold white")
            if transaction['description']:
                success_text.append(f"📝 {transaction['description']}", style="dim")
            
            self.console.print(Panel(success_text, border_style="green", box=box.ROUNDED))
            self.console.print()
        
        # Display AI response (clean version without JSON)
        clean_response = response.split('```json')[0].strip()
        
        ai_panel = Panel(
            Markdown(clean_response),
            title="[bold cyan]🤖 AI Assistant[/bold cyan]",
            border_style="cyan",
            box=box.ROUNDED
        )
        self.console.print(ai_panel)
        self.console.print()
    
    def show_help(self):
        """Display help information."""
        help_text = """
**Commands:**
- `balance` - Show current balance
- `transactions` - Show recent transactions  
- `summary` - Show category summary
- `help` - Show this help message
- `quit` / `exit` - Exit the application

**Natural Language:**
- "I spent $50 on groceries"
- "Add $2000 income from salary"
- "What's my spending pattern?"
- "Show me insights on my finances"
"""
        self.console.print(Panel(Markdown(help_text), title="[bold]Help[/bold]", border_style="yellow"))
        self.console.print()
    
    def run(self):
        """Main application loop."""
        self.display_header()
        self.display_balance()
        
        self.console.print("[dim]Type 'help' for commands or just chat naturally![/dim]\n")
        
        while self.running:
            try:
                # Get user input with custom prompt
                user_input = Prompt.ask("[bold green]You[/bold green]").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['quit', 'exit', 'q']:
                    self.console.print("\n[bold cyan]👋 Goodbye! Stay financially healthy![/bold cyan]\n")
                    self.running = False
                    break
                
                elif user_input.lower() == 'balance':
                    self.display_balance()
                
                elif user_input.lower() in ['transactions', 'txn', 'history']:
                    self.display_transactions()
                
                elif user_input.lower() in ['summary', 'categories']:
                    self.display_category_summary()
                
                elif user_input.lower() == 'help':
                    self.show_help()
                
                else:
                    # Process with AI
                    self.process_ai_response(user_input)
            
            except KeyboardInterrupt:
                self.console.print("\n\n[bold cyan]👋 Goodbye! Stay financially healthy![/bold cyan]\n")
                self.running = False
                break
            
            except Exception as e:
                self.console.print(f"\n[bold red]Error:[/bold red] {e}\n")
        
        # Cleanup
        self.db.close()


def main():
    """Entry point for the application."""
    app = FinanceAgentCLI()
    app.run()


if __name__ == "__main__":
    main()
