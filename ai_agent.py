import os
from typing import Annotated, Literal, TypedDict
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from dotenv import load_dotenv

from tools import add_transaction, get_balance, get_recent_transactions, get_category_summary

# Load environment variables
load_dotenv()

# Define the tools list
tools = [add_transaction, get_balance, get_recent_transactions, get_category_summary]

# System prompt for the agent
SYSTEM_PROMPT = """You are an advanced AI Finance Agent. Your goal is to help users track their finances, check balances, and analyze spending.

You have access to a database via tools. 
- ALWAYS check the database (e.g., get_balance) before assuming the user's financial state.
- If the user wants to add a transaction, call `add_transaction`.
- If the user asks for insights, check recent transactions or category summaries first.
- Be concise and helpful. formatting your response in a clean, readable way.
- If you perform an action (like adding a transaction), confirm it clearly to the user.
"""

# Define the State
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# Define the Agent Node
def agent_node(state: AgentState):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {"messages": [SystemMessage(content="Error: GROQ_API_KEY not found.")]}
    
    llm = ChatGroq(
        temperature=0.5,
        model_name="llama-3.3-70b-versatile",
        api_key=api_key
    )
    
    # Bind tools to the LLM
    llm_with_tools = llm.bind_tools(tools)
    
    # Prepend system message if it's the first turn or just let it be part of history logic
    # ideally we prepend it to the list if not present, but for simplicity we rely on 
    # the LLM instance or a preamble. Let's explicitely add it to the call.
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

# Build the Graph
builder = StateGraph(AgentState)

builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")
builder.add_conditional_edges(
    "agent",
    tools_condition,
)
builder.add_edge("tools", "agent")

# Compile the graph
finance_graph = builder.compile()

class FinanceAIAgent:
    """Wrapper class to maintain compatibility with server.py styles if needed, 
    but mainly serves as the interface to the graph."""
    
    def __init__(self):
        self.graph = finance_graph
    
    def chat(self, user_message: str, thread_id: str = "default_thread") -> dict:
        """
        Process a message through the LangGraph agent.
        
        Args:
            user_message: The user's input.
            thread_id: Unique ID for the conversation thread.
            
        Returns:
            Dictionary containing the 'response' text and any 'action' metadata 
            (though distinct action metadata is less relevant in pure agent mode, 
            we return the final text).
        """
        
        config = {"configurable": {"thread_id": thread_id}}
        
        # Stream or invoke. We use invoke for simplicity here.
        # We pass the user message as a HumanMessage
        final_state = self.graph.invoke(
            {"messages": [HumanMessage(content=user_message)]},
            config=config
        )
        
        # Extract the last message content
        last_message = final_state["messages"][-1]
        response_text = last_message.content
        
        return {
            "response": response_text,
            # In basic LangGraph, we don't explicitly extract "actions" for the frontend 
            # unless we parse tool calls from history. The Agent confirms actions in text.
            # We can leave action_taken as None or implement parsing if the frontend *needs* it to trigger updates.
            # Given the frontend calls for data refresh separately on action_taken, let's heuristic check.
            "action_taken": self._check_for_updates(final_state["messages"])
        }

    def _check_for_updates(self, messages: list[BaseMessage]):
        """Check if any tool calls were made in the last turn that imply a data update."""
        # Look backwards from the end
        # If we see a ToolMessage acting on 'add_transaction', we return True/Metadata
        for msg in reversed(messages):
            if msg.type == "tool":
                 # ToolMessage usually has a name or we check the preceding AI message tool_calls
                 # LangChain ToolMessage doesn't always have 'name' easily strictly accessible without tracking the call ID.
                 # Simpler heuristic: Check if 'Transaction ID' is in the tool output content.
                 if "Transaction ID" in str(msg.content):
                     return {"type": "transaction_added"} 
            if msg.type == "human":
                break # Stop checking once we hit the user's input
        return None
