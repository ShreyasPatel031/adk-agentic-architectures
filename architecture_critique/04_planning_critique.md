# Critique for 04_planning Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

The `04_planning` agent correctly implements a Plan-and-Execute architecture using an ADK `SequentialAgent`. The implementation consists of three distinct sub-agents defined in `planning_agent.yaml`:
1.  **Planner:** Creates a step-by-step plan and saves it to the state with `output_key: "plan"`.
2.  **Executor:** Receives the `{plan}` from the state, executes it using its tools, and saves the results with `output_key: "results"`.
3.  **Synthesizer:** Receives the `{results}` from the state and formulates the final answer.

## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Sub-Agent Communication Failure

**Applies to this architecture**: YES - CRITICAL

**Problem**: When using `SequentialAgent` with sub-agents directly, the Executor **does not receive** the Planner's output, and the Synthesizer doesn't receive the Executor's results.

**Root Cause**: ADK's `SequentialAgent` treats sub-agents as independent execution units, not as tools that return results.

**Evidence**:
```python
# ❌ THIS DOESN'T WORK
planning_agent = SequentialAgent(
    name="PlanningAgent",
    sub_agents=[planner, executor, synthesizer]
)
# Planner runs → plan lost
# Executor runs → has no plan to execute
# Synthesizer runs → has no results to synthesize
```

**Solution**: Wrap sub-agents with `AgentTool`:

```python
from google.adk.tools.agent_tool import AgentTool

planner_tool = AgentTool(agent=planner)
executor_tool = AgentTool(agent=executor)
synthesizer_tool = AgentTool(agent=synthesizer)

root_agent = Agent(
    name="PlanningAgent",
    tools=[planner_tool, executor_tool, synthesizer_tool],
    instruction="""
    You are a planning agent. Follow this process:
    1. Use planner_tool to create a step-by-step plan
    2. Use executor_tool with the plan to execute each step
    3. Use synthesizer_tool with the results to create final answer
    """
)
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Tool Calling Not Verified

**Applies to this architecture**: YES

**Problem**: Executor's tools may not be called during execution.

**Solution**: Add execution logging:

```python
def add_logging(tool):
    original_run = tool.run_async
    async def logged_run(*args, **kwargs):
        logger.info(f"🔧 {tool.name} START: {kwargs}")
        result = await original_run(*args, **kwargs)
        logger.info(f"✅ {tool.name} END: {type(result)}")
        return result
    tool.run_async = logged_run
    return tool

# Apply to all Executor's tools
executor_tools = [add_logging(tool) for tool in executor.tools]
```

**Priority**: 🟡 MEDIUM

### ❌ Issue 3: Plan Execution Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify that Executor actually follows the Planner's plan.

**Solution**: Verify information flow:

```python
def test_planning_agent_execution():
    """Verify Planner → Executor → Synthesizer flow."""
    
    tracker = ExecutionTracker()
    
    # Instrument all sub-agents
    planner_tool = instrument_agent(planner, tracker)
    executor_tool = instrument_agent(executor, tracker)
    synthesizer_tool = instrument_agent(synthesizer, tracker)
    
    # Run
    result = agent.run("Create and execute a plan for X")
    
    # Verify execution order
    assert tracker.correct_order(["Planner", "Executor", "Synthesizer"]), \
        f"Wrong order: {tracker.calls}"
    
    # Verify information flow
    plan = tracker.get_output("Planner")
    results = tracker.get_output("Executor")
    final = tracker.get_output("Synthesizer")
    
    assert plan is not None, "Planner produced no plan!"
    assert results is not None, "Executor produced no results!"
    assert final is not None, "Synthesizer produced no output!"
    
    # Verify Executor used the plan
    assert has_overlap(plan, results), "Executor didn't use plan!"
```

**Priority**: 🔴 HIGH

## Required Changes

### Priority: 🔴 HIGH

1. **Wrap Sub-Agents with AgentTool**
   - Current: Uses SequentialAgent (broken)
   - Required: Wrap Planner, Executor, Synthesizer as tools
   - Effort: 2 hours

2. **Add Execution Logging**
   - Current: No visibility into tool calls
   - Required: Log all tool executions
   - Effort: 1 hour

3. **Verify Information Flow**
   - Current: Assumed plan flows to executor
   - Required: Verify plan → execution → synthesis
   - Effort: 1-2 hours

4. **Add Comprehensive Tests**
   - Current: Basic output tests only
   - Required: Verify execution order and information flow
   - Effort: 2-3 hours

**Total Estimated Effort**: 6-8 hours

### Code Updates Required

```python
# In planning_agent.py

from google.adk.tools.agent_tool import AgentTool

def create_planning_agent(config: dict) -> Agent:
    """Create planning agent with AgentTool wrapper."""
    
    # Create sub-agents
    planner = Agent(
        name="Planner",
        instruction=config['planner_instruction']
    )
    
    executor = Agent(
        name="Executor",
        tools=resolve_tools(config['executor_tools']),
        instruction=config['executor_instruction']
    )
    
    synthesizer = Agent(
        name="Synthesizer",
        instruction=config['synthesizer_instruction']
    )
    
    # Wrap as tools
    planner_tool = AgentTool(agent=planner)
    executor_tool = AgentTool(agent=executor)
    synthesizer_tool = AgentTool(agent=synthesizer)
    
    # Add logging
    planner_tool = add_logging(planner_tool)
    executor_tool = add_logging(executor_tool)
    synthesizer_tool = add_logging(synthesizer_tool)
    
    # Create root agent
    root_agent = Agent(
        name="PlanningAgent",
        tools=[planner_tool, executor_tool, synthesizer_tool],
        instruction="""
        You are a planning agent. Follow this process:
        1. Use planner_tool to create a detailed step-by-step plan
        2. Use executor_tool with the plan to execute each step
        3. Use synthesizer_tool with the results to create the final answer
        
        Always execute in this order and pass information between steps.
        """
    )
    
    return root_agent
```

## Architectural Assessment

- **❌ Current Pattern**: Uses `SequentialAgent` which doesn't enable sub-agent communication
- **✅ Required Pattern**: Use `AgentTool` wrapper with explicit tool calling
- **⚠️ Testing**: Current tests don't verify actual execution or information flow
- **⚠️ Information Flow**: Not verified in current implementation

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**

**Priority**: 🔴 **HIGH** - Core architecture pattern is broken

**Estimated Effort**: 6-8 hours
- Wrap sub-agents with AgentTool (2h)
- Add execution logging (1h)
- Verify information flow (1-2h)
- Add comprehensive tests (2-3h)

## Conclusion

The `04_planning` agent **appears to work** but has **critical architectural flaws** discovered during GAIA testing:

1. **Sub-agents don't communicate** - Must use AgentTool wrapper
2. **Plan doesn't reach Executor** - Information flow broken
3. **Results don't reach Synthesizer** - Information flow broken
4. **Tool calls not verified** - Must add execution tracking

**This is a HIGH PRIORITY fix** - the current implementation cannot work correctly without AgentTool wrapper.

## References

- See: `GAIA_LEARNINGS.md` - Section 1: Sub-Agent Communication Problem
- See: `TESTING_GUIDE.md` - Template: Sequential Agent Test
- See: `ARCHITECTURE_FIX_SUMMARY.md` - Sequential Architectures