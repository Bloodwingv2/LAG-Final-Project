# PRD: GitHub Issue Tracker & Analyzer
## LangGraph Ambient Agent - Final Course Project

---

## 1. Overview
**Product**: Read-only GitHub issue monitoring agent that runs continuously in the background, analyzes new issues using LLM, and generates insights without any repository modification capabilities.

**Tech Stack**: LangGraph, Groq API (llama-3.3-70b), GitHub API v3, pytest

---

## 2. Core Functionality

### What It Does
- Polls GitHub repository for new issues every 5 minutes
- Analyzes issue content using Groq LLM
- Categorizes issues (bug/feature/question/documentation/other)
- Assigns priority levels (high/medium/low)
- Tracks processed issues in local JSON storage
- Generates periodic summary reports
- Operates autonomously without user intervention

### What It Doesn't Do (Safety Constraints)
- ❌ No write operations to GitHub
- ❌ No issue creation, commenting, or modifications
- ❌ No label additions or changes
- ❌ No pull request interactions
- ❌ READ-ONLY access only

---

## 3. Technical Architecture

### LangGraph State Machine
```
START → fetch_issues → analyze_issues → save_state → generate_summary → END
                    ↓ (no new issues)
                    END
```

### State Definition
```python
AgentState = {
    repo_owner: str,
    repo_name: str,
    new_issues: List[IssueData],
    analyzed_issues: List[Tuple[IssueData, AnalysisResult]],
    processed_issue_numbers: List[int],
    last_check_time: Optional[str],
    error: Optional[str]
}
```

### Nodes
1. **fetch_issues**: GET GitHub API, filter new issues
2. **analyze_issues**: Groq LLM categorization & priority
3. **save_state**: Persist to JSON storage
4. **generate_summary**: Create insights report

---

## 4. Project Structure
```
github_issue_tracker/
├── src/
│   ├── agent.py           # LangGraph StateGraph
│   ├── nodes.py           # Node functions
│   ├── state.py           # TypedDict definitions
│   ├── github_client.py   # GitHub API (read-only)
│   ├── analyzer.py        # Groq integration
│   ├── storage.py         # JSON persistence
│   └── config.py          # Environment config
├── tests/
│   ├── conftest.py        # Pytest fixtures
│   ├── test_agent.py      # Graph flow tests
│   ├── test_nodes.py      # Node unit tests
│   ├── test_github.py     # API client tests
│   ├── test_analyzer.py   # Groq analysis tests
│   └── test_storage.py    # Persistence tests
├── main.py                # Entry point
├── requirements.txt
├── .env.example
└── README.md
```

---

## 5. Safety Implementation

### GitHub Client Safety
```python
def _validate_read_only(self, method: str):
    if method.upper() != 'GET':
        raise PermissionError(
            f"{method} blocked. Agent is read-only."
        )
```

### Token Requirements
- GitHub Personal Access Token
- Scope: **public_repo** (read-only) ONLY
- No write, admin, or workflow permissions

### Runtime Checks
- Assert all HTTP methods are GET before execution
- Log all API calls for audit trail
- Fail fast on any write attempt

---

## 6. Pytest Test Suite

### Coverage Requirements
- Minimum 80% code coverage
- All nodes tested individually
- Full graph execution tested
- Mock all external APIs (GitHub, Groq)

### Test Categories
1. **Unit Tests**: Each node function isolated
2. **Integration Tests**: Complete graph flow
3. **Safety Tests**: Write operation blocking
4. **Error Handling**: API failures, rate limits
5. **Parametrized Tests**: Multiple issue scenarios

### Key Fixtures (conftest.py)
- `mock_github_response`: Sample issue data
- `mock_groq_response`: Sample analysis
- `mock_storage`: Temporary JSON file
- `sample_state`: Valid AgentState

---

## 7. Configuration

### Environment Variables
```bash
GITHUB_TOKEN=ghp_xxxxx          # Read-only token
GROQ_API_KEY=gsk_xxxxx          # Groq API key
REPO_OWNER=username             # Target repo owner
REPO_NAME=repository            # Target repo name
POLL_INTERVAL=300               # Seconds (5 min)
```

### Storage
- Local JSON file: `.issue_tracker_state.json`
- Atomic writes to prevent corruption
- Stores: processed IDs, timestamps, analyses

---

## 8. Groq LLM Integration

### Model
- **llama-3.3-70b-versatile**

### Analysis Prompt Template
```
Analyze this GitHub issue:
Title: {title}
Body: {body}

Return JSON:
{
  "category": "bug|feature|question|documentation|other",
  "priority": "high|medium|low",
  "summary": "1-2 sentence summary",
  "sentiment": "positive|neutral|negative"
}
```

### Error Handling
- Retry logic for API failures
- Fallback to "other" category on parse errors
- Log all LLM interactions

---

## 9. Execution Flow

### Main Loop
```python
while True:
    result = graph.invoke(initial_state)
    print(f"Analyzed {len(result['analyzed_issues'])} issues")
    time.sleep(POLL_INTERVAL)
```

### Conditional Logic
- Skip analysis if no new issues
- Only process issues created after last check
- Filter out pull requests automatically

---

## 10. Deliverables

### Code Requirements
- ✅ Type hints on all functions
- ✅ Docstrings (Google style)
- ✅ Error handling throughout
- ✅ Logging with appropriate levels
- ✅ PEP 8 compliant

### Documentation
- README with setup instructions
- How to generate read-only GitHub token
- Running instructions (agent + tests)
- Example output screenshots
- Safety guarantees explained

### Dependencies (requirements.txt)
```
langgraph>=0.2.0
langchain-core
langchain-groq
requests
python-dotenv
pytest
pytest-mock
pytest-cov
```

---

## 11. Success Criteria

### Functional
- [ ] Successfully polls GitHub every 5 minutes
- [ ] Accurately categorizes issues using Groq
- [ ] Persists state between runs
- [ ] Generates readable summaries
- [ ] No repository modifications ever

### Testing
- [ ] All tests pass
- [ ] 80%+ code coverage
- [ ] Write operations blocked and tested
- [ ] Mocks prevent real API calls during tests

### Quality
- [ ] Clean, documented code
- [ ] No hardcoded values
- [ ] Graceful error handling
- [ ] Production-ready logging

---

## 12. Future Enhancements (Out of Scope)
- Webhook support instead of polling
- Multi-repository monitoring
- Slack/Discord notifications
- Web dashboard for visualization
- Issue similarity detection
- Trend analysis over time

---

## Acceptance Criteria
This project demonstrates mastery of:
1. LangGraph state machine design
2. Ambient agent patterns (background operation)
3. External API integration (GitHub, Groq)
4. Comprehensive pytest testing with mocks
5. Production safety considerations
6. Clean code practices