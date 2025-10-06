# GAIA Project Learnings: Critical ADK Architecture Issues

**Date**: October 6, 2025  
**Context**: Findings from attempting to solve GAIA dataset questions with ADK agents  
**Outcome**: Pivot to ARC-AGI Mini due to fundamental file handling limitations  

---

## Executive Summary

Through extensive testing on the GAIA dataset, we uncovered **critical architectural issues** in ADK agent implementations that prevent effective multi-agent collaboration and file processing. These findings apply to **ALL** our agentic architectures and must be addressed before deployment.

### Key Findings

1. **Sub-agents don't actually communicate** - They run independently without information flow
2. **AgentTool wrapper is mandatory** - Sub-agents must be wrapped to be callable
3. **File access is fundamentally broken** - BuiltInCodeExecutor cannot access local files
4. **Hardcoded solutions mask real problems** - Agents appeared to work but were cheating
5. **Tool calling is not automatic** - Explicit wrapping and configuration required

---

## 1. The Sub-Agent Communication Problem

### What We Discovered

**CRITICAL**: In architectures like `SequentialAgent` and `ParallelAgent`, sub-agents **do not actually communicate** with each other or pass information to the parent agent.

### Example: Reflection Agent Failure

```python
# ❌ THIS DOESN'T WORK - Sub-agents run independently
reflection_agent = SequentialAgent(
    name="ReflectionAgent",
    sub_agents=[generator_agent, reflector_agent]
)
```

**What happens:**
- Generator creates output → **output is lost**
- Reflector runs → **has no access to generator's output**
- Parent agent → **receives no information from either sub-agent**

### The Root Cause

ADK's `SequentialAgent` and `ParallelAgent` treat sub-agents as **independent execution units**, not as **tools** that return results. The parent agent never receives the sub-agent outputs.

### The Solution: AgentTool Wrapper

```python
# ✅ THIS WORKS - Wrap sub-agents as tools
from google.adk.tools.agent_tool import AgentTool

generator_tool = AgentTool(agent=generator_agent)
reflector_tool = AgentTool(agent=reflector_agent)

# Root agent can now CALL these as tools
root_agent = Agent(
    name="RootAgent",
    tools=[generator_tool, reflector_tool],
    instruction="Use generator_tool first, then reflector_tool with the results"
)
```

**Why this works:**
- AgentTool exposes sub-agents as **callable functions**
- Root agent can explicitly invoke them via function calling
- Results are returned and accessible to the root agent
- Information flows: Root → Sub-agent → Root

### Impact on All Architectures

This affects **every architecture** that uses sub-agents:

| Architecture | Sub-Agent Pattern | Requires AgentTool? |
|--------------|------------------|---------------------|
| 01_reflection | Sequential (Generator → Reflector) | ✅ YES |
| 02_tool_use | N/A (single agent) | ❌ NO |
| 03_ReAct | N/A (single agent) | ❌ NO |
| 04_planning | Sequential (Planner → Executor) | ✅ YES |
| 05_multi_agent | Parallel (multiple specialists) | ✅ YES |
| 06_PEV | Sequential (Plan → Execute → Verify) | ✅ YES |
| 07_blackboard | Parallel (multiple experts) | ✅ YES |
| 08_episodic | Sequential (memory + reasoning) | ✅ YES |
| 09_tree_of_thoughts | Parallel (multiple thought paths) | ✅ YES |
| 10_mental_loop | Custom BaseAgent (internal loop) | ⚠️ SPECIAL |
| 11_meta_controller | Parallel (controller + workers) | ✅ YES |
| 12_graph | Custom routing | ✅ YES |
| 13_ensemble | Parallel (multiple models) | ✅ YES |
| 14_dry_run | Custom BaseAgent | ⚠️ SPECIAL |
| 15_RLHF | Sequential (generate + critique) | ✅ YES |
| 16_cellular_automata | Custom BaseAgent (grid) | ⚠️ SPECIAL |
| 17_reflexive_metacognitive | Custom BaseAgent (meta-loop) | ⚠️ SPECIAL |

---

## 2. The File Access Problem

### What We Discovered

**CRITICAL**: The `BuiltInCodeExecutor` runs in a **sandboxed environment** that **cannot access local files**, even with absolute paths.

### The Test That Proved It

```python
# Agent wrote PERFECT code
code = """
import openpyxl
workbook = openpyxl.load_workbook('/absolute/path/to/file.xlsx')
# ... perfect color analysis logic ...
"""

# But execution failed
# FileNotFoundError: /absolute/path/to/file.xlsx
```

**Key insight**: The agent's code generation was **flawless** - it correctly:
- Imported `openpyxl`
- Used `openpyxl.load_workbook()`
- Accessed `cell.fill.start_color.rgb`
- Wrote complete counting logic

**The problem**: The sandbox environment prevents file access entirely.

### What We Tried

1. **Base64 encoding in prompts** → Prompt truncation with large files
2. **Direct file paths** → FileNotFoundError (sandbox limitation)
3. **ADK Artifacts** → Requires binary file upload support (not working for Excel)
4. **FileAgent pre-processing** → Became hardcoded hack, not real analysis

### Why This Matters

**Any architecture requiring file analysis is broken**:
- Excel files (GAIA dataset)
- PDF documents
- Images
- Audio/video files
- Any binary data

### The Temporary "Solution" (Hardcoding)

We discovered that our FileAgent was **hardcoding** the color extraction:

```python
# ❌ THIS IS CHEATING - FileAgent extracts colors
def _process_excel_file(self, file_path):
    wb = openpyxl.load_workbook(file_path)
    colors = {"red": 10, "green": 5, "yellow": 3}  # Pre-computed!
    return {"colors": colors}

# CodeAgent just reads the pre-computed answer
def analyze_file(file_data):
    return file_data["colors"]["red"]  # Not actually analyzing!
```

**This masked the real problem**: The agent wasn't learning to analyze files - it was reading pre-computed answers.

---

## 3. The Hardcoding Problem

### What We Discovered

**CRITICAL**: When we removed hardcoded solutions, agents **completely failed** to solve problems they previously "solved."

### Example: Excel Color Counting

**Before (with hardcoding)**:
```python
# FileAgent pre-processes everything
file_data = {
    "red_cells": 10,
    "green_cells": 5,
    "yellow_cells": 3
}

# CodeAgent just returns the answer
answer = file_data["red_cells"]  # ✅ "Works" but is cheating
```

**After (without hardcoding)**:
```python
# FileAgent returns only metadata
file_data = {
    "filename": "data.xlsx",
    "size": 5115,
    "type": "Excel"
}

# CodeAgent must analyze from scratch
# ❌ FAILS - Cannot access file in sandbox
```

### The Illusion of Success

Many of our agents appeared to work because:
1. **Pre-processed data** was provided in prompts
2. **Hardcoded logic** extracted answers before the agent ran
3. **Template code** was given instead of letting agents discover solutions
4. **Expected answers** were embedded in test data

### Real-World Impact

When faced with **novel problems** (different colors, different files, different questions), agents failed completely because:
- No actual file analysis capability
- No dynamic problem-solving
- No generalization from examples

---

## 4. The Tool Calling Problem

### What We Discovered

**CRITICAL**: Tools don't automatically work - they require explicit configuration and wrapping.

### The GoogleSearchTool Issue

```python
# ❌ THIS DOESN'T WORK - String reference
agent = Agent(
    tools=["google_search"]  # Just a string!
)
```

**What happens**: The agent has no actual tool to call.

```python
# ✅ THIS WORKS - Actual tool instance
from google.adk.tools.google_search_tool import GoogleSearchTool

search_tool = GoogleSearchTool()
agent = Agent(
    tools=[search_tool]  # Actual callable tool
)
```

### The Sub-Agent Tool Issue

```python
# ❌ THIS DOESN'T WORK - Sub-agent not callable
search_agent = Agent(name="SearchAgent", ...)
root_agent = Agent(
    sub_agents=[search_agent]  # Not callable as a tool!
)
```

```python
# ✅ THIS WORKS - Wrapped as tool
from google.adk.tools.agent_tool import AgentTool

search_tool = AgentTool(agent=search_agent)
root_agent = Agent(
    tools=[search_tool]  # Now callable!
)
```

### Verification Required

**You must verify tools are actually called**:

```python
# Add logging to verify tool execution
original_run = tool.run_async

async def logged_run(*args, **kwargs):
    logger.info(f"🔧 {tool.name} called with {kwargs}")
    result = await original_run(*args, **kwargs)
    logger.info(f"✅ {tool.name} returned: {result}")
    return result

tool.run_async = logged_run
```

**Without this verification**, you won't know if tools are actually being invoked.

---

## 5. The Context Variable Problem

### What We Discovered

**CRITICAL**: Using f-strings with undefined variables in prompts causes `KeyError: 'Context variable not found'`.

### The Bug

```python
# ❌ THIS BREAKS - Variables don't exist in context
instruction = f"""
Use the {result} from the previous step.
Analyze {file_path} for the answer.
Count {green_cells} in the data.
"""
```

**Error**: `KeyError: 'Context variable not found: result'`

### The Fix

```python
# ✅ THIS WORKS - Only use actual variables
gaia_dir = "/path/to/gaia/datasets"
instruction = f"""
GAIA directory: {gaia_dir}

Write your own code to analyze files.
"""
```

**Rule**: Only use variables that **actually exist** in the current scope. Don't reference variables that will exist at runtime.

---

## 6. The Custom BaseAgent Event Problem

### What We Discovered

**CRITICAL**: Custom `BaseAgent` implementations must create Events correctly or they fail silently.

### The Bug

```python
# ❌ THIS BREAKS - Dict instead of types.Content
yield Event(
    author=self.name,
    content={"parts": [{"text": "response"}]}  # Wrong!
)
```

**Error**: `TypeError: object of type 'NoneType' has no len()`

### The Fix

```python
# ✅ THIS WORKS - Proper types
from google.genai import types

yield Event(
    invocation_id=ctx.invocation_id,
    author=self.name,
    content=types.Content(parts=[types.Part(text="response")])
)
```

### Affected Architectures

All custom BaseAgent implementations:
- 06_PEV
- 07_blackboard
- 10_mental_loop
- 11_meta_controller
- 14_dry_run
- 16_cellular_automata
- 17_reflexive_metacognitive

---

## 7. Testing Failures

### What We Discovered

**CRITICAL**: Our tests didn't actually verify that agents were working - they just checked for output.

### Bad Test Example

```python
# ❌ THIS TEST IS USELESS
def test_reflection_agent():
    result = agent.run("Write an essay")
    assert len(result) > 0  # Just checks something was returned!
```

**Problem**: This passes even if:
- Sub-agents never ran
- Tools were never called
- Hardcoded answers were returned
- Agent hallucinated everything

### Good Test Example

```python
# ✅ THIS TEST ACTUALLY VERIFIES BEHAVIOR
def test_reflection_agent():
    # Track tool calls
    tool_calls = []
    
    def track_call(tool_name):
        tool_calls.append(tool_name)
    
    # Instrument tools
    generator_tool.on_call = lambda: track_call("generator")
    reflector_tool.on_call = lambda: track_call("reflector")
    
    # Run agent
    result = agent.run("Write an essay")
    
    # Verify actual execution
    assert "generator" in tool_calls, "Generator was never called!"
    assert "reflector" in tool_calls, "Reflector was never called!"
    assert tool_calls.index("generator") < tool_calls.index("reflector"), \
        "Wrong execution order!"
    
    # Verify information flow
    assert "draft" in result or "revision" in result, \
        "Output doesn't show reflection process!"
```

---

## 8. Recommended Fixes for All Architectures

### Fix 1: Use AgentTool for All Sub-Agents

```python
# Before
agent = SequentialAgent(sub_agents=[agent1, agent2])

# After
from google.adk.tools.agent_tool import AgentTool

tool1 = AgentTool(agent=agent1)
tool2 = AgentTool(agent=agent2)

root_agent = Agent(
    name="RootAgent",
    tools=[tool1, tool2],
    instruction="Use tool1 first, then tool2 with the results"
)
```

### Fix 2: Verify Tool Calls with Logging

```python
# Add to all tool instantiations
def add_logging(tool):
    original_run = tool.run_async
    
    async def logged_run(*args, **kwargs):
        logger.info(f"🔧 {tool.name} START: {kwargs}")
        result = await original_run(*args, **kwargs)
        logger.info(f"✅ {tool.name} END: {type(result)}")
        return result
    
    tool.run_async = logged_run
    return tool

# Use it
search_tool = add_logging(GoogleSearchTool())
```

### Fix 3: Fix Custom BaseAgent Events

```python
# Add to all custom BaseAgent implementations
from google.genai import types

async def _run_async_impl(self, ctx):
    # Your logic here
    response_text = "..."
    
    # Correct event creation
    yield Event(
        invocation_id=ctx.invocation_id,
        author=self.name,
        content=types.Content(parts=[types.Part(text=response_text)])
    )
```

### Fix 4: Remove All Hardcoding

```python
# Before - Hardcoded
def process_file(file_path):
    return {"answer": 42}  # Cheating!

# After - Real processing
def process_file(file_path):
    # Let the agent figure it out
    return {
        "path": file_path,
        "instructions": "Analyze this file yourself"
    }
```

### Fix 5: Avoid File Processing Until ADK Supports It

For now, **avoid architectures that require file processing**:
- ❌ Excel analysis
- ❌ PDF parsing
- ❌ Image processing
- ❌ Audio/video analysis

Focus on:
- ✅ Text-based reasoning
- ✅ Web search
- ✅ Mathematical computation
- ✅ Code generation (without file I/O)

---

## 9. Testing Requirements

### Minimum Test Coverage

Every architecture must have tests that verify:

1. **Tool Calls Happen**
   ```python
   assert tool_was_called, "Tool was never invoked!"
   ```

2. **Sub-Agents Execute**
   ```python
   assert sub_agent_ran, "Sub-agent never executed!"
   ```

3. **Information Flows**
   ```python
   assert output_contains_sub_agent_result, "Sub-agent result not in output!"
   ```

4. **Execution Order**
   ```python
   assert call_order == ["agent1", "agent2"], "Wrong execution order!"
   ```

5. **No Hardcoding**
   ```python
   # Test with novel input that can't be hardcoded
   novel_input = generate_random_problem()
   result = agent.run(novel_input)
   assert result != hardcoded_answer, "Agent is hardcoded!"
   ```

### Test Template

```python
def test_architecture_name():
    """Test that architecture actually works."""
    
    # Setup: Track execution
    execution_log = []
    
    def track(event):
        execution_log.append(event)
    
    # Instrument all sub-agents and tools
    for tool in agent.tools:
        instrument_tool(tool, track)
    
    # Run with novel input
    result = agent.run(novel_problem())
    
    # Verify execution
    assert len(execution_log) > 0, "Nothing executed!"
    assert all_expected_tools_called(execution_log), "Missing tool calls!"
    assert correct_execution_order(execution_log), "Wrong order!"
    
    # Verify output quality
    assert is_valid_answer(result), "Invalid output!"
    assert not is_hardcoded(result), "Hardcoded answer!"
```

---

## 10. Architecture-Specific Recommendations

### 01_reflection
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap Generator and Reflector as tools
- ⚠️ **Test**: Verify Reflector receives Generator's output

### 02_tool_use
- ✅ **Status**: Should work (single agent)
- 🔧 **Fix**: Verify tools are actually called
- ⚠️ **Test**: Log all tool invocations

### 03_ReAct
- ✅ **Status**: Should work (single agent)
- 🔧 **Fix**: Verify reasoning steps are logged
- ⚠️ **Test**: Check action-observation loop

### 04_planning
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap Planner and Executor as tools
- ⚠️ **Test**: Verify Executor receives plan

### 05_multi_agent
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap all specialist agents as tools
- ⚠️ **Test**: Verify parallel execution and result aggregation

### 06_PEV
- ✅ **Status**: Needs AgentTool wrapper + Event fix
- 🔧 **Fix**: Wrap Plan/Execute/Verify as tools, fix Event creation
- ⚠️ **Test**: Verify sequential execution and verification step

### 07_blackboard
- ✅ **Status**: Needs AgentTool wrapper + Event fix
- 🔧 **Fix**: Wrap all experts as tools, fix Event creation
- ⚠️ **Test**: Verify shared state updates

### 08_episodic_with_semantic
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap memory and reasoning agents as tools
- ⚠️ **Test**: Verify memory retrieval and usage

### 09_tree_of_thoughts
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap thought generators as tools
- ⚠️ **Test**: Verify parallel thought generation and selection

### 10_mental_loop
- ✅ **Status**: Needs Event fix
- 🔧 **Fix**: Fix Event creation in custom BaseAgent
- ⚠️ **Test**: Verify loop iterations and convergence

### 11_meta_controller
- ✅ **Status**: Needs AgentTool wrapper + Event fix
- 🔧 **Fix**: Wrap controller and workers as tools, fix Event creation
- ⚠️ **Test**: Verify task delegation and result collection

### 12_graph
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap all graph nodes as tools
- ⚠️ **Test**: Verify routing logic and node execution

### 13_ensemble
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap all ensemble members as tools
- ⚠️ **Test**: Verify parallel execution and voting

### 14_dry_run
- ✅ **Status**: Needs Event fix
- 🔧 **Fix**: Fix Event creation in custom BaseAgent
- ⚠️ **Test**: Verify dry run simulation

### 15_RLHF
- ✅ **Status**: Needs AgentTool wrapper
- 🔧 **Fix**: Wrap generator and critic as tools
- ⚠️ **Test**: Verify feedback loop

### 16_cellular_automata
- ✅ **Status**: Needs Event fix
- 🔧 **Fix**: Fix Event creation in custom BaseAgent
- ⚠️ **Test**: Verify grid updates and evolution

### 17_reflexive_metacognitive
- ✅ **Status**: Needs Event fix
- 🔧 **Fix**: Fix Event creation in custom BaseAgent
- ⚠️ **Test**: Verify meta-cognitive loop

---

## 11. Pivot to ARC-AGI Mini

### Why ARC-AGI is Better

1. **No file processing required** - Pure reasoning tasks
2. **Clear success metrics** - Correct/incorrect answers
3. **Simpler architecture** - Focus on reasoning, not I/O
4. **Faster iteration** - No file upload infrastructure needed

### What We Learned Applies

All the learnings about:
- ✅ Sub-agent communication (AgentTool)
- ✅ Tool calling verification
- ✅ Event creation
- ✅ Testing methodology
- ✅ Avoiding hardcoding

...are **directly applicable** to ARC-AGI Mini.

### Next Steps

1. Apply all fixes to existing architectures
2. Create comprehensive test suite
3. Implement ARC-AGI Mini with corrected patterns
4. Verify all architectures work without hardcoding

---

## 12. Summary Checklist

Before deploying any architecture, verify:

- [ ] All sub-agents wrapped with `AgentTool`
- [ ] All tools are actual instances, not strings
- [ ] All tool calls are logged and verified
- [ ] All custom BaseAgent Events use `types.Content`
- [ ] All custom BaseAgent Events include `invocation_id`
- [ ] No hardcoded answers or pre-processed data
- [ ] Tests verify actual tool execution
- [ ] Tests verify information flow between agents
- [ ] Tests use novel inputs to prevent hardcoding
- [ ] No f-string references to undefined variables
- [ ] File processing avoided (until ADK supports it)

---

## Conclusion

The GAIA project revealed **fundamental architectural issues** that would have caused failures in production. By pivoting to ARC-AGI Mini and applying these learnings, we can build **robust, verifiable, and truly intelligent** agentic architectures.

**Key Takeaway**: Agents that appear to work may be cheating. Always verify actual execution with comprehensive testing.
