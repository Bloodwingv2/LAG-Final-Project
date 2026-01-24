# Finance AI Agent 💰

A modern, AI-powered CLI application for tracking personal finances with natural language interaction.

## Features

- 🤖 **AI-Powered Chat Interface** - Natural language finance tracking using Groq API
- 💾 **SQLite Database** - Local storage for all transactions
- 🎨 **Beautiful CLI** - Modern interface with spinners, gradients, and rich formatting
- 📊 **Financial Insights** - AI-generated spending analysis and recommendations
- ⚡ **Fast & Lightweight** - Minimal dependencies, runs locally

## Setup

### 1. Create Virtual Environment

**Windows:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
python -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Key

**Option 1: Use .env file (Recommended)**

Create a `.env` file in the project root:
```
GROQ_API_KEY=your-groq-api-key-here
```

Or copy the example file:
```bash
copy .env.example .env
# Then edit .env and add your API key
```

**Option 2: Interactive Setup**

Just run the application - it will prompt you to enter your API key and offer to save it to `.env` automatically!

### 4. Run the Application

**Using the run script (Windows):**
```powershell
.\run.ps1
```

**Or manually:**
```bash
# Make sure venv is activated first
python finance_agent.py
```

## Usage

### Commands

- `balance` - Show current balance
- `transactions` - Show recent transactions
- `summary` - Show category summary
- `help` - Show help message
- `quit` / `exit` - Exit application

### Natural Language Examples

Just chat naturally with the AI:

- "I spent $50 on groceries"
- "Add $2000 income from salary"
- "What's my current balance?"
- "Show me my spending pattern"
- "Give me financial insights"

## Project Structure

```
├── finance_agent.py    # Main CLI application
├── ai_agent.py         # Groq API integration
├── database.py         # SQLite database manager
├── requirements.txt    # Python dependencies
└── finance.db         # SQLite database (created on first run)
```

## Technologies

- **Rich** - Beautiful terminal formatting
- **Groq** - Fast AI inference
- **SQLite** - Lightweight database
- **Python 3.8+** - Core language

## Screenshots

The CLI features:
- 💰 Gradient headers with emojis
- 📊 Beautiful tables for transactions
- 🎨 Color-coded income (green) and expenses (red)
- ⚡ Active spinners during AI processing
- 💬 Interactive chat interface

---

**Note:** Make sure you have a Groq API key. Get one at [console.groq.com](https://console.groq.com)
