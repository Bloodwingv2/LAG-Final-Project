import os
import json
from typing import Annotated, Literal, TypedDict
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage, AIMessage, ToolMessage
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
        Process a message through the LangGraph agent (Non-streaming).
        """
        config = {"configurable": {"thread_id": thread_id}}
        final_state = self.graph.invoke(
            {"messages": [HumanMessage(content=user_message)]},
            config=config
        )
        last_message = final_state["messages"][-1]
        response_text = last_message.content
        return {
            "response": response_text,
            "action_taken": self._check_for_updates(final_state["messages"])
        }

    async def stream_chat(self, user_message: str, thread_id: str = "default_thread"):
        """
        Stream events from the LangGraph agent.
        Yields dictionaries like: {"type": "status", "text": "..."} or {"type": "message", "text": "..."}
        """
        config = {"configurable": {"thread_id": thread_id}}
        
        inputs = {"messages": [HumanMessage(content=user_message)]}
        
        # We iterate over the stream of updates
        async for event in self.graph.astream(inputs, config=config, stream_mode="updates"):
            for node, values in event.items():
                if node == "agent":
                    # Agent finished, check for tool calls
                    last_msg = values["messages"][-1]
                    if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
                         for tool_call in last_msg.tool_calls:
                             tool_name = tool_call["name"]
                             yield {"type": "status", "text": f"Calling tool: {tool_name}..."}
                    elif isinstance(last_msg, AIMessage):
                        # Final response (presumably, or intermediate text)
                        yield {"type": "message", "text": last_msg.content}
                        
                        # Check for implicit actions in passing
                        # Ideally we check the whole history at end, but we can't easily do that in stream updates
                        # efficiently without keeping state.
                        # For simplicity, if we get a final message, we assume done?
                        pass

                elif node == "tools":
                    # Tools finished executing
                     yield {"type": "status", "text": "Processing tool output..."}
                     
                     # We can inspect the tool outputs here too if we want
                     messages = values["messages"]
                     for msg in messages:
                         if isinstance(msg, ToolMessage):
                             if "Transaction ID" in str(msg.content):
                                 yield {"type": "action", "data": {"type": "transaction_added"}}

    def _check_for_updates(self, messages: list[BaseMessage]):
        """Check if any tool calls were made in the last turn that imply a data update."""
        for msg in reversed(messages):
            if msg.type == "tool":
                 if "Transaction ID" in str(msg.content):
                     return {"type": "transaction_added"} 
            if msg.type == "human":
                break
        return None
