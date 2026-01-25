from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import uvicorn
import os
from dotenv import load_dotenv

# Import our existing classes
from database import FinanceDatabase
from ai_agent import FinanceAIAgent

# Load environment variables
load_dotenv()

app = FastAPI(title="Finance Agent API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize global instances
# We do this at startup or lazily. For simplicity here, global is okay 
# since we are running a single worker for local dev.
db = FinanceDatabase()
try:
    ai_agent = FinanceAIAgent()
except Exception as e:
    print(f"Error initializing AI agent: {e}")
    ai_agent = None

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    action_taken: Optional[Dict] = None

@app.on_event("shutdown")
def shutdown_event():
    db.close()

@app.post("/api/chat")
async def chat(request: ChatRequest):
    if not ai_agent:
        raise HTTPException(status_code=500, detail="AI Agent not initialized (check API key)")
    
    user_input = request.message
    
    # Get context
    balance = db.get_balance()
    recent_txns = db.get_transactions(limit=5)
    
    context = {
        "balance": balance,
        "recent_transactions": recent_txns
    }
    
    # Get AI response
    try:
        response_text = ai_agent.chat(user_input, context)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    # Check for actions
    transaction = ai_agent.extract_transaction(response_text)
    action_result = None
    
    if transaction:
        try:
            db.add_transaction(
                amount=transaction['amount'],
                category=transaction['category'],
                transaction_type=transaction['type'],
                description=transaction['description']
            )
            action_result = transaction
        except Exception as e:
            print(f"Error adding transaction: {e}")
            # We don't fail the request, just note it in logs usually, 
            # but user might want to know. For now let's assume success if no exception.

    # Clean response (remove the JSON block if present to avoid double showing)
    clean_response = response_text.split('```json')[0].strip()
    
    return {
        "response": clean_response,
        "action_taken": action_result
    }

@app.get("/api/balance")
async def get_balance():
    return db.get_balance()

@app.get("/api/transactions")
async def get_transactions(limit: int = 10):
    return db.get_transactions(limit=limit)

@app.get("/api/summary")
async def get_summary():
    return db.get_category_summary()

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
