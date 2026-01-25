from fastapi import FastAPI, HTTPException, Body
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import uvicorn
import os
import json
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

@app.on_event("shutdown")
def shutdown_event():
    db.close()

@app.post("/api/chat")
async def chat(request: ChatRequest):
    if not ai_agent:
        raise HTTPException(status_code=500, detail="AI Agent not initialized (check API key)")
    
    user_input = request.message
    
    async def event_generator():
        try:
            async for event in ai_agent.stream_chat(user_input):
                yield json.dumps(event) + "\n"
        except Exception as e:
            yield json.dumps({"type": "message", "text": f"Error: {str(e)}"}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")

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
