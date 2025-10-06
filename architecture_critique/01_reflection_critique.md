# Critique for 01_reflection Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

The `01_reflection` agent implements the reflection architecture using an ADK `SequentialAgent`. The implementation consists of two distinct sub-agents as defined in the `reflection_agent.yaml`:
1.  **Generator:** Creates an initial draft of the content.
2.  **Reflector:** Critiques the draft and then rewrites it, incorporating its own feedback.

## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Sub-Agent Communication Failure

**Problem**: When using `SequentialAgent` with sub-agents directly, the Reflector **does not receive** the Generator's output.

**Root Cause**: ADK's `SequentialAgent` treats sub-agents as independent execution units, not as tools that return results. Information does not flow between sub-agents.

**Evidence**:
```python
# ❌ THIS DOESN'T WORK
reflection_agent = SequentialAgent(
    name="ReflectionAgent",
    sub_agents=[generator_agent, reflector_agent]
)
# Generator runs → output lost
# Reflector runs → has no access to generator's output
```

### ✅ Solution: AgentTool Wrapper

**Fix**: Wrap sub-agents with `AgentTool` to make them callable:

```python
from google.adk.tools.agent_tool import AgentTool

generator_tool = AgentTool(agent=generator_agent)
reflector_tool = AgentTool(agent=reflector_agent)

root_agent = Agent(
    name="ReflectionAgent",
    tools=[generator_tool, reflector_tool],
    instruction="Use generator_tool first, then reflector_tool with the results"
)
```

**Why this works**:
- AgentTool exposes sub-agents as callable functions
- Root agent can explicitly invoke them via function calling
- Results are returned and accessible
- Information flows: Root → Generator → Root → Reflector → Root

### ❌ Issue 2: Tool Calling Not Verified

**Problem**: Tests don't verify that Generator and Reflector are actually called.

**Fix**: Add execution tracking:

```python
# Verify tools are actually called
execution_tracker = ExecutionTracker()
generator_tool = instrument_tool(generator_tool, execution_tracker)
reflector_tool = instrument_tool(reflector_tool, execution_tracker)

result = agent.run("Write an essay")

assert execution_tracker.tool_called("Generator"), "Generator never called!"
assert execution_tracker.tool_called("Reflector"), "Reflector never called!"
assert execution_tracker.correct_order(["Generator", "Reflector"]), "Wrong order!"
```

### ❌ Issue 3: Context Variable Errors

**Problem**: Using undefined variables in f-strings causes `KeyError: 'Context variable not found'`.

**Example**:
```python
# ❌ BREAKS
instruction = f"Use the {result} from the previous step"
# Error: KeyError: 'Context variable not found: result'
```

**Fix**: Only use variables that exist in the current scope.

## Required Changes

### 1. Update Agent Creation

**Current** (`reflection_agent.py`):
```python
# Uses SequentialAgent (broken)
reflection_agent = SequentialAgent(
    name="ReflectionAgent",
    sub_agents=[generator, reflector]
)
```

**Required**:
```python
# Use AgentTool wrapper
from google.adk.tools.agent_tool import AgentTool

generator_tool = AgentTool(agent=generator)
reflector_tool = AgentTool(agent=reflector)

root_agent = Agent(
    name="ReflectionAgent",
    tools=[generator_tool, reflector_tool],
    instruction="""
    You are a reflection agent. Follow this process:
    1. Use generator_tool to create an initial draft
    2. Use reflector_tool with the draft to critique and improve it
    3. Return the final improved version
    """
)
```

### 2. Add Execution Logging

```python
# Add to resolve_tools function
def add_logging(tool):
    original_run = tool.run_async
    
    async def logged_run(*args, **kwargs):
        logger.info(f"🔧 {tool.name} START")
        result = await original_run(*args, **kwargs)
        logger.info(f"✅ {tool.name} END: {type(result)}")
        return result
    
    tool.run_async = logged_run
    return tool

generator_tool = add_logging(AgentTool(agent=generator))
reflector_tool = add_logging(AgentTool(agent=reflector))
```

### 3. Update Tests

Add to `tests/behavior/reflection/`:

```python
def test_reflection_agent_execution():
    """Verify Generator and Reflector actually execute."""
    
    tracker = ExecutionTracker()
    
    # Create and instrument agent
    agent = create_reflection_agent(config)
    agent.tools[0] = instrument_tool(agent.tools[0], tracker)  # Generator
    agent.tools[1] = instrument_tool(agent.tools[1], tracker)  # Reflector
    
    # Run
    result = agent.run("Write an essay about AI")
    
    # Verify execution
    assert tracker.tool_called("Generator"), "Generator never called!"
    assert tracker.tool_called("Reflector"), "Reflector never called!"
    assert tracker.correct_order(["Generator", "Reflector"]), "Wrong order!"
    
    # Verify information flow
    gen_output = tracker.get_output("Generator")
    ref_output = tracker.get_output("Reflector")
    
    assert gen_output is not None, "Generator produced no output!"
    assert ref_output is not None, "Reflector produced no output!"
    assert has_overlap(gen_output, ref_output), \
        "Reflector doesn't reference Generator's output!"
```

## Architectural Assessment

- **❌ Current Pattern**: Uses `SequentialAgent` which doesn't enable sub-agent communication
- **✅ Required Pattern**: Use `AgentTool` wrapper with explicit tool calling
- **⚠️ Testing**: Current tests don't verify actual execution
- **⚠️ Information Flow**: Not verified in current implementation

## Migration Status

**Status**: ⚠️ **REQUIRES FIXES**

**Priority**: 🔴 **HIGH** - Core architecture pattern affects all multi-agent systems

**Estimated Effort**: 2-4 hours
- Update agent creation to use AgentTool
- Add execution logging
- Create comprehensive tests
- Verify information flow

## Conclusion

The `01_reflection` agent **appears to work** but has **critical architectural flaws** discovered during GAIA testing:

1. **Sub-agents don't communicate** - Must use AgentTool wrapper
2. **Tool calls not verified** - Must add execution tracking
3. **Tests insufficient** - Must verify actual execution and information flow

**These issues apply to ALL multi-agent architectures** and must be fixed before deployment.

## References

- See: `GAIA_LEARNINGS.md` - Section 1: Sub-Agent Communication Problem
- See: `TESTING_GUIDE.md` - Template: Sequential Agent Test
- See: `CRITICAL_FIXES.md` - AgentTool Wrapper Pattern
