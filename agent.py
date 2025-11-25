import os
from datetime import datetime, timedelta
from typing import TypedDict, List, Annotated
import operator

from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
import requests

# Load environment variables from .env file
load_dotenv()

# Configuration
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
REPO_OWNER = os.getenv("REPO_OWNER", "your-username")  # Fallback to default
REPO_NAME = os.getenv("REPO_NAME", "your-repo")  # Fallback to default

# SAFETY MODE: Set to True to prevent any write operations to GitHub
READ_ONLY_MODE = os.getenv("READ_ONLY_MODE", "true").lower() == "true"

# Initialize LLM
llm = ChatGroq(
    api_key=GROQ_API_KEY,
    model="llama-3.3-70b-versatile",
    temperature=0
)

# State definition
class AgentState(TypedDict):
    issues: List[dict]
    analyzed_issues: Annotated[List[dict], operator.add]
    last_check_time: str
    actions_taken: Annotated[List[str], operator.add]


# Safety wrapper for GitHub API calls
def safe_github_request(method: str, url: str, **kwargs) -> requests.Response:
    """
    Safely make GitHub API requests with read-only protection.
    Only allows GET requests in READ_ONLY_MODE.
    """
    method = method.upper()
    
    # SAFETY CHECK: Block all write operations in read-only mode
    if READ_ONLY_MODE and method not in ["GET", "HEAD"]:
        raise PermissionError(
            f"🛑 BLOCKED: {method} request to {url} - READ_ONLY_MODE is enabled. "
            f"Set READ_ONLY_MODE=false in .env to enable write operations."
        )
    
    # Additional safety: Block dangerous endpoints
    dangerous_patterns = [
        "/repos/.*/.*/delete",
        "/repos/.*/.*/.*/delete", 
        "/user/repos/.*/transfer",
    ]
    
    import re
    for pattern in dangerous_patterns:
        if re.search(pattern, url):
            raise PermissionError(f"🛑 BLOCKED: Dangerous endpoint {url}")
    
    return requests.request(method, url, **kwargs)


# Node functions
def fetch_new_issues(state: AgentState) -> AgentState:
    """Fetch new GitHub issues from the repository (READ-ONLY operation)."""
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    # Calculate time threshold (last 24 hours if no previous check)
    if state.get("last_check_time"):
        since = state["last_check_time"]
    else:
        since = (datetime.now() - timedelta(hours=24)).isoformat()
    
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/issues"
    params = {
        "state": "open",
        "since": since,
        "per_page": 10
    }
    
    try:
        # Using safe_github_request instead of requests.get directly
        response = safe_github_request("GET", url, headers=headers, params=params)
        response.raise_for_status()
        issues = response.json()
        
        # Filter out pull requests (GitHub API returns PRs as issues)
        issues = [issue for issue in issues if "pull_request" not in issue]
        
        print(f"✓ Fetched {len(issues)} new issues")
        
        return {
            **state,
            "issues": issues,
            "last_check_time": datetime.now().isoformat()
        }
    except Exception as e:
        print(f"✗ Error fetching issues: {e}")
        return {**state, "issues": []}


def analyze_issues(state: AgentState) -> AgentState:
    """Analyze issues using LLM for classification and insights."""
    if not state["issues"]:
        print("No new issues to analyze")
        return state
    
    analyzed = []
    
    for issue in state["issues"]:
        analysis_prompt = f"""Analyze this GitHub issue and provide:
1. Priority level (High/Medium/Low)
2. Issue type (bug/feature/documentation/question/other)
3. Suggested labels (max 3)
4. Brief summary (1 sentence)

Issue Title: {issue['title']}
Issue Body: {issue.get('body', 'No description provided')[:500]}

Respond in this exact format:
Priority: [level]
Type: [type]
Labels: [label1, label2, label3]
Summary: [summary]
"""
        
        try:
            messages = [
                SystemMessage(content="You are a helpful GitHub issue triage assistant."),
                HumanMessage(content=analysis_prompt)
            ]
            
            response = llm.invoke(messages)
            analysis = response.content
            
            analyzed_issue = {
                "number": issue["number"],
                "title": issue["title"],
                "url": issue["html_url"],
                "author": issue["user"]["login"],
                "created_at": issue["created_at"],
                "analysis": analysis
            }
            
            analyzed.append(analyzed_issue)
            print(f"✓ Analyzed issue #{issue['number']}: {issue['title']}")
            
        except Exception as e:
            print(f"✗ Error analyzing issue #{issue['number']}: {e}")
    
    return {**state, "analyzed_issues": analyzed}


def decide_actions(state: AgentState) -> AgentState:
    """Decide what actions to take based on analysis."""
    if not state.get("analyzed_issues"):
        return state
    
    actions = []
    
    for issue in state["analyzed_issues"]:
        # Parse the analysis
        analysis = issue["analysis"]
        
        # Extract priority
        if "Priority: High" in analysis:
            action = f"🚨 HIGH PRIORITY: Issue #{issue['number']} needs immediate attention"
            actions.append(action)
        
        # Check for bug type
        if "Type: bug" in analysis.lower():
            action = f"🐛 BUG DETECTED: Issue #{issue['number']} - {issue['title']}"
            actions.append(action)
        
        # Log action taken
        action = f"Triaged issue #{issue['number']}: {issue['title']}"
        actions.append(action)
    
    return {**state, "actions_taken": actions}


def report_results(state: AgentState) -> AgentState:
    """Generate a summary report of the agent's actions."""
    print("\n" + "="*60)
    print("GITHUB ISSUE TRACKER AGENT REPORT")
    print("="*60)
    print(f"Check Time: {state['last_check_time']}")
    print(f"Issues Processed: {len(state.get('analyzed_issues', []))}")
    print("\n--- ANALYZED ISSUES ---")
    
    for issue in state.get("analyzed_issues", []):
        print(f"\nIssue #{issue['number']}: {issue['title']}")
        print(f"Author: {issue['author']}")
        print(f"URL: {issue['url']}")
        print(f"Analysis:\n{issue['analysis']}")
        print("-" * 60)
    
    print("\n--- ACTIONS TAKEN ---")
    for action in state.get("actions_taken", []):
        print(f"• {action}")
    
    print("="*60 + "\n")
    return state


# Build the graph
def create_agent_graph():
    """Create the LangGraph workflow."""
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("fetch_issues", fetch_new_issues)
    workflow.add_node("analyze_issues", analyze_issues)
    workflow.add_node("decide_actions", decide_actions)
    workflow.add_node("report", report_results)
    
    # Define the flow
    workflow.set_entry_point("fetch_issues")
    workflow.add_edge("fetch_issues", "analyze_issues")
    workflow.add_edge("analyze_issues", "decide_actions")
    workflow.add_edge("decide_actions", "report")
    workflow.add_edge("report", END)
    
    return workflow.compile()


# Main execution
def run_agent():
    """Run the GitHub issue tracker agent."""
    print("🤖 Starting GitHub Issue Tracker Agent...")
    print(f"🔒 Safety Mode: READ_ONLY_MODE = {READ_ONLY_MODE}")
    
    if READ_ONLY_MODE:
        print("   ✓ All write operations are BLOCKED")
        print("   ✓ Only reading issues - no modifications will be made")
    else:
        print("   ⚠️  WRITE MODE ENABLED - Agent can modify repository")
    
    print()
    
    # Create and run the graph
    app = create_agent_graph()
    
    initial_state = {
        "issues": [],
        "analyzed_issues": [],
        "last_check_time": None,
        "actions_taken": []
    }
    
    final_state = app.invoke(initial_state)
    
    return final_state


if __name__ == "__main__":
    # Validate environment variables
    if not GITHUB_TOKEN:
        print("⚠️  Please set GITHUB_TOKEN environment variable")
        exit(1)
    
    if not GROQ_API_KEY:
        print("⚠️  Please set GROQ_API_KEY environment variable")
        exit(1)
    
    # Run the agent
    run_agent()
    
    # For continuous monitoring, you could add:
    # import time
    # while True:
    #     run_agent()
    #     print("Sleeping for 1 hour...")
    #     time.sleep(3600)  # Check every hour