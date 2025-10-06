# Critique for 06_PEV Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

The `06_PEV` agent is an excellent implementation of the Planner-Executor-Verifier (PEV) architecture, complete with a self-correction loop.

The architecture is as follows:
- A root `SequentialAgent` orchestrates the main workflow.
- The first step is a `LoopAgent` with a max iteration limit, which provides the retry mechanism.
- Inside the `LoopAgent`, there are three sub-agents: `Planner`, `Executor`, and `Verifier`.
    1.  **Planner:** Creates the plan.
    2.  **Executor:** Executes the plan.
    3.  **Verifier:** Checks the result. If successful, it outputs JSON with `status: SUCCESS`.
- A custom `StopChecker` agent is programmatically injected into the loop. It inspects the `Verifier`'s output and terminates the loop when it sees `SUCCESS`, correctly implementing the conditional exit for the retry loop.
- The final step of the root `SequentialAgent` is a `Synthesizer` that presents the final, verified result.

## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Sub-Agent Communication Failure

**Applies to this architecture**: YES - CRITICAL

**Problem**: Planner → Executor → Verifier information flow is broken. Each agent runs independently without receiving previous outputs.

**Root Cause**: `LoopAgent` with sub-agents doesn't enable information flow between sequential steps.

**Evidence**:
```python
# ❌ THIS DOESN'T WORK
pev_loop = LoopAgent(
    sub_agents=[planner, executor, verifier]
)
# Planner creates plan → plan lost
# Executor runs → has no plan to execute
# Verifier runs → has no execution to verify
```

**Solution**: Wrap sub-agents with `AgentTool`:

```python
from google.adk.tools.agent_tool import AgentTool

planner_tool = AgentTool(agent=planner)
executor_tool = AgentTool(agent=executor)
verifier_tool = AgentTool(agent=verifier)

pev_coordinator = Agent(
    name="PEVCoordinator",
    tools=[planner_tool, executor_tool, verifier_tool],
    instruction="""
    You coordinate the Plan-Execute-Verify cycle.
    
    Process:
    1. Use planner_tool to create a plan
    2. Use executor_tool with the plan to execute it
    3. Use verifier_tool to verify the execution
    4. If verification fails, repeat from step 1 with feedback
    5. If verification succeeds, return the verified result
    
    Maximum 3 retry attempts.
    """
)
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Custom BaseAgent Event Creation Error

**Applies to this architecture**: YES - CRITICAL

**Problem**: The custom `StopChecker` agent likely creates Events incorrectly, causing silent failures.

**Error**: `TypeError: object of type 'NoneType' has no len()`

**Solution**: Fix Event creation in StopChecker:

```python
from google.genai import types

class StopChecker(BaseAgent):
    async def _run_async_impl(self, ctx):
        # Get verifier output
        verifier_output = ctx.state.get('verifier_output', '')
        
        # Check for SUCCESS
        should_stop = 'SUCCESS' in verifier_output
        
        # ❌ WRONG
        # yield Event(
        #     author=self.name,
        #     content={"parts": [{"text": str(should_stop)}]}
        # )
        
        # ✅ CORRECT
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            content=types.Content(parts=[types.Part(text=str(should_stop))])
        )
```

**Priority**: 🔴 HIGH

### ❌ Issue 3: Verification Loop Not Tracked

**Applies to this architecture**: YES

**Problem**: Can't verify the retry loop is working - don't know how many iterations occur or if verification improves.

**Solution**: Add loop tracking:

```python
def test_pev_retry_loop():
    """Verify PEV retry loop works."""
    
    tracker = ExecutionTracker()
    
    # Instrument all sub-agents
    planner_tool = instrument_agent(planner, tracker)
    executor_tool = instrument_agent(executor, tracker)
    verifier_tool = instrument_agent(verifier, tracker)
    
    # Run with a task that should fail first time
    result = agent.run("Complex task requiring retry")
    
    # Verify multiple iterations
    planner_calls = tracker.get_call_count("Planner")
    executor_calls = tracker.get_call_count("Executor")
    verifier_calls = tracker.get_call_count("Verifier")
    
    assert planner_calls > 1, "No retry - planner called once!"
    assert executor_calls > 1, "No retry - executor called once!"
    assert verifier_calls > 1, "No retry - verifier called once!"
    
    # Verify final verification succeeded
    final_verification = tracker.get_output("Verifier")
    assert "SUCCESS" in final_verification, "Final verification failed!"
```

**Priority**: 🔴 HIGH

## Required Changes

### Priority: 🔴 HIGH

1. **Wrap Sub-Agents with AgentTool**
   - Current: Uses LoopAgent with sub-agents (broken)
   - Required: Wrap Planner, Executor, Verifier as tools
   - Effort: 2-3 hours

2. **Fix Custom BaseAgent Event Creation**
   - Current: StopChecker uses dict for Event content
   - Required: Use types.Content with invocation_id
   - Effort: 1 hour

3. **Add Loop Iteration Tracking**
   - Current: No visibility into retry loop
   - Required: Track iterations and verification attempts
   - Effort: 1-2 hours

4. **Verify Self-Correction Works**
   - Current: Unknown if feedback improves execution
   - Required: Verify Planner receives Verifier feedback
   - Effort: 2-3 hours

5. **Add Comprehensive Tests**
   - Current: Basic output tests only
   - Required: Verify retry loop, information flow, self-correction
   - Effort: 2-3 hours

**Total Estimated Effort**: 8-12 hours

### Code Updates Required

```python
# In pev_agent.py

from google.adk.tools.agent_tool import AgentTool
from google.genai import types

def create_pev_agent(config: dict) -> Agent:
    """Create PEV agent with AgentTool wrapper and correct Events."""
    
    # Create sub-agents
    planner = Agent(name="Planner", instruction=config['planner_instruction'])
    executor = Agent(name="Executor", tools=resolve_tools(config['executor_tools']), 
                    instruction=config['executor_instruction'])
    verifier = Agent(name="Verifier", instruction=config['verifier_instruction'])
    
    # Wrap as tools
    planner_tool = AgentTool(agent=planner)
    executor_tool = AgentTool(agent=executor)
    verifier_tool = AgentTool(agent=verifier)
    
    # Add logging
    planner_tool = add_logging(planner_tool)
    executor_tool = add_logging(executor_tool)
    verifier_tool = add_logging(verifier_tool)
    
    # Create PEV coordinator with retry logic
    pev_coordinator = Agent(
        name="PEVCoordinator",
        tools=[planner_tool, executor_tool, verifier_tool],
        instruction="""
        You coordinate the Plan-Execute-Verify cycle with self-correction.
        
        Process:
        1. Use planner_tool to create a detailed plan
        2. Use executor_tool with the plan to execute it
        3. Use verifier_tool to verify the execution results
        4. If verification fails:
           - Analyze the failure
           - Use planner_tool again with feedback to create improved plan
           - Repeat from step 2
        5. If verification succeeds, return the verified result
        
        Maximum 3 retry attempts. Track your iteration count.
        """
    )
    
    return pev_coordinator

# Fix StopChecker Event creation
class StopChecker(BaseAgent):
    async def _run_async_impl(self, ctx):
        verifier_output = ctx.state.get('verifier_output', '')
        should_stop = 'SUCCESS' in verifier_output
        
        # ✅ CORRECT Event creation
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            content=types.Content(parts=[types.Part(text=str(should_stop))])
        )
```

## Architectural Assessment

- **❌ Current Pattern**: Uses `LoopAgent` which doesn't enable information flow
- **✅ Required Pattern**: Use `AgentTool` wrapper with coordinator managing PEV cycle
- **❌ Event Creation**: Custom BaseAgent uses incorrect Event format
- **⚠️ Testing**: Current tests don't verify retry loop or self-correction

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**

**Priority**: 🔴 **HIGH** - Core architecture pattern is broken + Event creation error

**Estimated Effort**: 8-12 hours
- Wrap sub-agents with AgentTool (2-3h)
- Fix Event creation (1h)
- Add loop tracking (1-2h)
- Verify self-correction (2-3h)
- Add comprehensive tests (2-3h)

## Conclusion

The `06_PEV` agent has **sophisticated architecture** but **critical flaws** discovered during GAIA testing:

1. **Sub-agents don't communicate** - Plan doesn't reach Executor, results don't reach Verifier
2. **Event creation is broken** - StopChecker will cause TypeError
3. **Retry loop not verified** - Can't confirm self-correction works
4. **Feedback not flowing** - Verifier feedback doesn't improve Planner

**This is a HIGH PRIORITY fix** - both the AgentTool wrapper AND Event creation must be fixed.

## References

- See: `GAIA_LEARNINGS.md` - Sections 1 (Sub-Agent) & 6 (Events)
- See: `TESTING_GUIDE.md` - Template: Sequential Agent Test
- See: `CRITICAL_FIXES.md` - Event Creation Pattern
- See: `ARCHITECTURE_FIX_SUMMARY.md` - Sequential + Custom BaseAgent