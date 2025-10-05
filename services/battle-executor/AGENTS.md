# AGENTS.md - AI Automation for Battle Executor

This document describes AI agent roles, automation strategies, and future AI-assisted features for the **battle-executor** service.

---

## 🎯 Purpose

The battle-executor service is designed to work with AI agents for:
1. **Code Review** - Validate Lua submissions, check security
2. **Performance Optimization** - Analyze bottlenecks, suggest improvements
3. **Test Generation** - Create test cases for battle scenarios
4. **Balance Analysis** - Detect overpowered strategies, suggest balance changes
5. **Documentation** - Keep docs in sync with code changes

---

## 🤖 AI Agent Roles

### 1. Security Agent

**Triggers:**
- On PR with changes to `lua_executor.py`
- On player code submission (optional pre-execution scan)

**Responsibilities:**
- Scan Lua code for malicious patterns
- Verify sandboxing is intact
- Check for resource exhaustion attempts
- Validate input sanitization

**Implementation:**
```yaml
# .github/workflows/security-scan.yml
name: Security Scan
on:
  pull_request:
    paths:
      - 'services/battle-executor/src/battle_executor/workers/lua_executor.py'
      - 'services/battle-executor/src/battle_executor/workers/tasks.py'

jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: AI Security Review
        run: |
          # Agent scans for:
          # - Dangerous Lua patterns (io., os., require, etc.)
          # - Resource limit bypasses
          # - Injection vulnerabilities
```

**Example Agent Prompt:**
```
Analyze this Lua executor code for security vulnerabilities:
- Check sandboxing implementation
- Verify dangerous functions are blocked
- Look for resource limit bypasses
- Identify potential injection attacks

File: lua_executor.py
[code content]

Return findings in JSON:
{
  "critical": [...],
  "warnings": [...],
  "suggestions": [...]
}
```

---

### 2. Performance Agent

**Triggers:**
- Nightly cron job
- After battle execution (monitor slow battles)

**Responsibilities:**
- Identify slow worker tasks
- Suggest Lupa optimization opportunities
- Analyze memory usage patterns
- Recommend scaling parameters

**Metrics to Monitor:**
```python
{
  "avg_battle_duration": 2.5,  # seconds
  "p95_execution_time": 5.0,
  "worker_utilization": 0.85,
  "memory_per_worker": "512MB",
  "queue_depth": {
    "battles": 12,
    "ranked": 3,
    "tournaments": 1
  }
}
```

**Agent Analysis:**
```
Given these metrics, identify:
1. Bottlenecks (CPU, memory, I/O)
2. Scaling recommendations (horizontal vs vertical)
3. Code optimization opportunities
4. Caching strategies

Output format:
{
  "bottlenecks": ["High Lupa initialization time"],
  "recommendations": [
    {
      "type": "code_optimization",
      "file": "lua_executor.py",
      "suggestion": "Cache LuaRuntime instances per worker",
      "expected_improvement": "30% faster"
    }
  ]
}
```

---

### 3. Balance Agent

**Triggers:**
- After tournament completion
- Weekly analysis of ranked battles

**Responsibilities:**
- Detect dominant strategies (>70% win rate)
- Identify underused game mechanics
- Suggest balance tweaks (damage, range, cooldowns)
- Generate counter-strategy examples

**Input Data:**
```python
{
  "strategy_stats": {
    "aggressive_rush": {
      "win_rate": 0.78,
      "avg_turns_to_win": 25,
      "most_used_actions": ["attack", "move"],
      "counter_strategies": ["kiting", "defensive"]
    },
    "defensive_turtle": {
      "win_rate": 0.42,
      "avg_turns_to_win": 150,
      "most_used_actions": ["scan", "move"],
      "counters": ["aggressive_rush"]
    }
  }
}
```

**Agent Output:**
```markdown
## Balance Report

### Overpowered: Aggressive Rush (78% win rate)

**Problem:** Too effective at close range with no drawbacks.

**Recommendations:**
1. Reduce base attack damage: 10 → 8
2. Increase attack cooldown: 1 turn → 2 turns
3. Add stamina mechanic (attacks drain energy)

**Counter-Strategy Example:**
```lua
-- Kiting strategy to counter aggressive rush
function onTurn()
  local enemies = sdk.scan(20)
  if #enemies > 0 then
    local closest = enemies[1]
    
    -- Maintain distance of 6-8 units
    if closest.distance < 6 then
      -- Retreat and shoot
      retreatFrom(closest.position)
      sdk.attack(closest.id)
    elseif closest.distance > 8 then
      -- Move closer
      moveToward(closest.position)
    else
      -- Optimal range, attack
      sdk.attack(closest.id)
    end
  end
end
```
```

---

### 4. Documentation Agent

**Triggers:**
- On PR merge to `main`
- When API endpoints change
- When configuration options added/removed

**Responsibilities:**
- Update README.md with API changes
- Generate OpenAPI spec automatically
- Keep examples in sync with actual code
- Update architecture diagrams

**Example Workflow:**
```yaml
# .github/workflows/docs-update.yml
name: Update Documentation
on:
  push:
    branches: [main]
    paths:
      - 'services/battle-executor/src/battle_executor/api/**'

jobs:
  docs-agent:
    runs-on: ubuntu-latest
    steps:
      - name: AI Doc Generator
        run: |
          # Agent analyzes code changes and updates:
          # 1. README.md API section
          # 2. OpenAPI spec (openapi.json)
          # 3. Example code snippets
          # 4. Architecture diagrams (mermaid)
```

---

### 5. Test Generation Agent

**Triggers:**
- On new feature PR
- When battle simulator logic changes

**Responsibilities:**
- Generate test cases for new features
- Create battle scenarios (unit tests)
- Produce edge case tests
- Generate Lua strategy examples

**Example:**
```python
# Agent generates pytest tests

def test_lua_executor_timeout():
    """Test that infinite loops are caught"""
    infinite_loop_code = """
    function onTurn()
      while true do end
    end
    """
    
    executor = LuaExecutor("test_player", infinite_loop_code)
    result = executor.execute_turn({}, mock_battle_state)
    
    assert result["success"] == False
    assert "timeout" in result["error"].lower()

def test_battle_simulator_two_players():
    """Test basic 1v1 battle"""
    # Agent generates realistic strategies
    player1_code = "..." # Aggressive bot
    player2_code = "..." # Defensive bot
    
    battle = BattleSimulator([
        LuaExecutor("p1", player1_code),
        LuaExecutor("p2", player2_code)
    ])
    
    while not battle.is_finished():
        battle.simulate_turn()
    
    result = battle.get_result()
    assert result.winner in ["p1", "p2"]
    assert result.turn_count > 0
```

---

## 🔄 CI/CD Integration

### GitHub Actions Workflow

```yaml
name: Battle Executor CI/CD

on:
  pull_request:
  push:
    branches: [main]

jobs:
  # Standard CI
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: pytest
  
  # AI Agents
  security-agent:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - name: Security Scan
        uses: ./.github/actions/security-agent
        with:
          files: 'services/battle-executor/src/**/*.py'
  
  performance-agent:
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - name: Performance Analysis
        uses: ./.github/actions/performance-agent
        with:
          metrics-endpoint: 'http://api/metrics'
  
  balance-agent:
    runs-on: ubuntu-latest
    if: github.event_name == 'schedule'  # Weekly cron
    steps:
      - name: Balance Analysis
        uses: ./.github/actions/balance-agent
        with:
          database-url: ${{ secrets.DATABASE_URL }}
  
  docs-agent:
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - name: Update Documentation
        uses: ./.github/actions/docs-agent
        with:
          files-changed: ${{ github.event.commits[0].modified }}
```

---

## 📊 Agent Metrics & Monitoring

### Track Agent Effectiveness

```python
# Store agent actions in PostgreSQL
class AgentAction:
    id: str
    agent_type: str  # security, performance, balance, docs, test
    timestamp: datetime
    trigger: str     # pr_review, nightly_scan, etc.
    findings: dict   # Agent output
    human_reviewed: bool
    accepted: bool
    impact: str      # critical, high, medium, low
```

### Agent Dashboard

```
┌─────────────────────────────────────────────────────────────┐
│          Agent Activity Dashboard                           │
├─────────────────────────────────────────────────────────────┤
│ Security Agent                                              │
│   Last run: 2 hours ago                                     │
│   Findings: 2 warnings (reviewed, fixed)                    │
│   Status: ✅ Healthy                                         │
├─────────────────────────────────────────────────────────────┤
│ Performance Agent                                           │
│   Last run: 1 day ago                                       │
│   Recommendations: 3 (1 implemented, 2 pending)             │
│   Impact: -15% latency after caching                        │
├─────────────────────────────────────────────────────────────┤
│ Balance Agent                                               │
│   Last run: 3 days ago                                      │
│   Strategies analyzed: 47                                   │
│   Rebalancing suggested: 2 mechanics                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎓 AI-Assisted Player Code Review

### Pre-Execution Validation

```python
async def validate_player_code(code: str) -> dict:
    """
    AI agent validates player code before execution
    
    Returns:
        {
            "valid": true/false,
            "issues": [...],
            "suggestions": [...]
        }
    """
    
    # Agent checks:
    # 1. Syntax errors
    # 2. Dangerous patterns
    # 3. Logic errors (unreachable code, etc.)
    # 4. Performance issues (nested loops, etc.)
    # 5. Best practices violations
    
    prompt = f"""
    Validate this Lua battle strategy code:
    
    ```lua
    {code}
    ```
    
    Check for:
    - Syntax errors
    - Security issues (blocked functions)
    - Logic errors
    - Performance anti-patterns
    - Missing error handling
    
    Return JSON:
    {{
      "valid": bool,
      "syntax_errors": [],
      "security_issues": [],
      "logic_warnings": [],
      "suggestions": []
    }}
    """
    
    # Call AI model (OpenAI, Claude, local LLM)
    response = await ai_model.complete(prompt)
    return json.loads(response)
```

### Integration with API

```python
@app.post("/battles/validate")
async def validate_strategy(code: str):
    """Validate player code before submission"""
    validation = await validate_player_code(code)
    
    if not validation["valid"]:
        raise HTTPException(400, detail=validation)
    
    return {
        "valid": True,
        "suggestions": validation["suggestions"]
    }
```

---

## 🚀 Future AI Features

### 1. AI Opponent Generator

Generate challenging AI opponents dynamically:

```python
def generate_ai_opponent(player_skill_level: int) -> str:
    """
    Generate Lua code for AI opponent matched to player skill
    
    Args:
        player_skill_level: 1-10 (beginner to expert)
    
    Returns:
        Generated Lua strategy code
    """
    
    prompt = f"""
    Generate a Lua battle strategy for skill level {player_skill_level}/10.
    
    Requirements:
    - Use sdk.scan(), sdk.attack(), sdk.move()
    - Include error handling
    - Appropriate complexity for skill level
    - Well-commented code
    
    Output only the Lua function onTurn().
    """
    
    return ai_model.complete(prompt)
```

### 2. Strategy Explanation Agent

Explain what a Lua strategy does in plain English:

```python
def explain_strategy(lua_code: str) -> str:
    """
    Generate human-readable explanation of strategy
    
    Returns:
        Markdown explanation of the strategy's logic
    """
    
    prompt = f"""
    Explain this Lua battle strategy in simple terms:
    
    ```lua
    {lua_code}
    ```
    
    Describe:
    - Overall strategy (aggressive, defensive, balanced)
    - Key decision points
    - Strengths and weaknesses
    - Recommended counters
    
    Output as markdown.
    """
    
    return ai_model.complete(prompt)
```

### 3. Auto-Tuning Agent

Automatically adjust game balance parameters:

```python
async def auto_tune_balance():
    """
    AI agent analyzes battle data and suggests parameter tweaks
    
    Runs weekly, proposes changes via PR
    """
    
    # Fetch battle statistics
    stats = await db.get_battle_statistics(days=7)
    
    prompt = f"""
    Analyze these battle statistics and suggest balance changes:
    
    {json.dumps(stats, indent=2)}
    
    Current game parameters:
    - Base attack damage: 10
    - Attack range: 5
    - Movement speed: 3
    - Action points per turn: 2
    
    Suggest up to 3 parameter changes to improve balance.
    Provide reasoning for each change.
    
    Output JSON:
    [
      {{
        "parameter": "base_attack_damage",
        "current": 10,
        "proposed": 8,
        "reason": "...",
        "expected_impact": "..."
      }}
    ]
    """
    
    suggestions = ai_model.complete(prompt)
    
    # Create PR with suggested changes
    await create_balance_pr(suggestions)
```

---

## 🛡️ AI Safety & Guardrails

### Principles

1. **Agents Assist, Humans Decide**
   - No auto-merge of AI-generated code
   - All changes require human review
   - Critical systems (security, balance) need manual approval

2. **Audit Trail**
   - Log all agent actions
   - Track acceptance/rejection rates
   - Measure impact of implemented suggestions

3. **Graceful Degradation**
   - Service works without AI agents
   - Agents are additive, not required
   - Manual processes available as fallback

4. **Privacy & Security**
   - No player code sent to external AI services
   - Use local LLMs for sensitive operations
   - Anonymize data before analysis

---

## 📝 Agent Development Checklist

When adding new AI agent:

- [ ] Define clear trigger conditions
- [ ] Specify expected input/output format
- [ ] Implement safety checks (rate limits, validation)
- [ ] Add human review step
- [ ] Create monitoring dashboard
- [ ] Document agent behavior
- [ ] Add unit tests for agent logic
- [ ] Set up failure alerts
- [ ] Define success metrics
- [ ] Plan for graceful degradation

---

## 🔗 Integration with Other Packages

### With `@florelabs/battle-sdk`

- Agents validate Lua code against SDK types
- Auto-generate SDK usage examples
- Keep SDK documentation in sync

### With `@florelabs/battle-viewer`

- Generate replay visualizations
- Create battle highlight reels
- Produce tutorial videos

### With `@florelabs/battle-blocks`

- Convert Blockly blocks to optimized Lua
- Suggest block improvements
- Generate block definitions from Lua patterns

---

## 🎯 Success Metrics

Track agent effectiveness:

```python
{
  "security_agent": {
    "scans_performed": 247,
    "vulnerabilities_found": 12,
    "false_positives": 3,
    "incidents_prevented": 9
  },
  "performance_agent": {
    "optimizations_suggested": 18,
    "implemented": 12,
    "avg_latency_improvement": "22%",
    "cost_savings": "$340/month"
  },
  "balance_agent": {
    "strategies_analyzed": 1203,
    "rebalancing_recommendations": 5,
    "implemented": 3,
    "win_rate_std_dev": 0.08  # Lower = more balanced
  },
  "docs_agent": {
    "updates_made": 34,
    "accuracy_rate": 0.94,
    "time_saved_hours": 12
  }
}
```

---

## 📞 Questions & Feedback

For questions about AI agent implementation:
- **Issues**: [GitHub Issues](https://github.com/florelabs/vault/issues)
- **Discussions**: [GitHub Discussions](https://github.com/florelabs/vault/discussions)
- **Email**: thomas@florelabs.dev

---

**Last Updated**: 2025-10-05  
**Version**: 1.0.0  
**Maintainer**: Thomas Florelli
