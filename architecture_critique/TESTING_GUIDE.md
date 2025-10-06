# ADK Agent Testing Guide: Verifying Real Execution

**Purpose**: Ensure agents actually work, not just appear to work  
**Context**: Lessons learned from GAIA project failures  

---

## The Testing Problem

### What We Were Doing Wrong

```python
# ❌ BAD TEST - Only checks output exists
def test_agent():
    result = agent.run("Solve this problem")
    assert len(result) > 0  # Meaningless!
```

**Why this is bad:**
- ✅ Passes if agent returns hardcoded answer
- ✅ Passes if agent hallucinates
- ✅ Passes if sub-agents never run
- ✅ Passes if tools are never called
- ❌ Doesn't verify actual execution

### What We Should Be Doing

```python
# ✅ GOOD TEST - Verifies actual execution
def test_agent():
    execution_trace = ExecutionTracker()
    
    # Instrument all components
    agent = create_instrumented_agent(execution_trace)
    
    # Run agent
    result = agent.run("Solve this problem")
    
    # Verify execution
    assert execution_trace.tool_called("search"), "Search never called!"
    assert execution_trace.agent_called("sub_agent"), "Sub-agent never called!"
    assert execution_trace.correct_order(["search", "analyze"]), "Wrong order!"
    
    # Verify output quality
    assert is_valid_solution(result), "Invalid solution!"
    assert not is_hardcoded(result), "Hardcoded answer!"
```

---

## Test Categories

### 1. Tool Execution Tests

**Purpose**: Verify tools are actually called

```python
def test_tool_execution():
    """Verify that tools are actually invoked."""
    
    # Track tool calls
    tool_calls = []
    
    # Create instrumented tool
    def track_tool_call(tool_name):
        def decorator(func):
            async def wrapper(*args, **kwargs):
                tool_calls.append(tool_name)
                return await func(*args, **kwargs)
            return wrapper
        return decorator
    
    # Apply to tool
    search_tool = GoogleSearchTool()
    search_tool.run_async = track_tool_call("search")(search_tool.run_async)
    
    # Create agent with tool
    agent = Agent(name="TestAgent", tools=[search_tool])
    
    # Run agent
    result = agent.run("Search for information about X")
    
    # Verify tool was called
    assert "search" in tool_calls, \
        f"Search tool was never called! Calls: {tool_calls}"
    
    # Verify result contains search information
    assert "search" in result.lower() or contains_external_info(result), \
        "Result doesn't contain search information!"
```

### 2. Sub-Agent Communication Tests

**Purpose**: Verify sub-agents actually communicate

```python
def test_sub_agent_communication():
    """Verify sub-agents pass information to each other."""
    
    # Track agent execution and outputs
    agent_outputs = {}
    
    def track_agent_output(agent_name):
        async def wrapper(original_func):
            async def inner(*args, **kwargs):
                result = await original_func(*args, **kwargs)
                agent_outputs[agent_name] = result
                return result
            return inner
        return wrapper
    
    # Create sub-agents
    generator = Agent(name="Generator", instruction="Generate a draft")
    reflector = Agent(name="Reflector", instruction="Critique and improve")
    
    # Wrap as tools
    from google.adk.tools.agent_tool import AgentTool
    gen_tool = AgentTool(agent=generator)
    ref_tool = AgentTool(agent=reflector)
    
    # Instrument
    gen_tool.run_async = track_agent_output("generator")(gen_tool.run_async)
    ref_tool.run_async = track_agent_output("reflector")(ref_tool.run_async)
    
    # Create root agent
    root = Agent(
        name="Root",
        tools=[gen_tool, ref_tool],
        instruction="Use generator first, then reflector with the results"
    )
    
    # Run
    result = root.run("Write an essay about AI")
    
    # Verify both agents ran
    assert "generator" in agent_outputs, "Generator never ran!"
    assert "reflector" in agent_outputs, "Reflector never ran!"
    
    # Verify information flow
    gen_output = agent_outputs["generator"]
    ref_output = agent_outputs["reflector"]
    
    # Reflector should reference generator's output
    assert has_overlap(gen_output, ref_output), \
        "Reflector doesn't reference generator's output!"
    
    # Final result should contain reflection
    assert "improve" in result.lower() or "critique" in result.lower(), \
        "Final result doesn't show reflection!"
```

### 3. Execution Order Tests

**Purpose**: Verify correct execution sequence

```python
def test_execution_order():
    """Verify agents execute in the correct order."""
    
    execution_order = []
    
    def track_execution(name):
        def decorator(func):
            async def wrapper(*args, **kwargs):
                execution_order.append(name)
                return await func(*args, **kwargs)
            return wrapper
        return decorator
    
    # Create sequential agents
    planner = Agent(name="Planner", instruction="Create a plan")
    executor = Agent(name="Executor", instruction="Execute the plan")
    verifier = Agent(name="Verifier", instruction="Verify execution")
    
    # Wrap as tools
    from google.adk.tools.agent_tool import AgentTool
    plan_tool = AgentTool(agent=planner)
    exec_tool = AgentTool(agent=executor)
    verify_tool = AgentTool(agent=verifier)
    
    # Instrument
    plan_tool.run_async = track_execution("planner")(plan_tool.run_async)
    exec_tool.run_async = track_execution("executor")(exec_tool.run_async)
    verify_tool.run_async = track_execution("verifier")(verify_tool.run_async)
    
    # Create root
    root = Agent(
        name="Root",
        tools=[plan_tool, exec_tool, verify_tool],
        instruction="Use planner, then executor, then verifier in order"
    )
    
    # Run
    result = root.run("Complete task X")
    
    # Verify order
    assert execution_order == ["planner", "executor", "verifier"], \
        f"Wrong execution order: {execution_order}"
    
    # Verify all steps completed
    assert all(step in result.lower() for step in ["plan", "execute", "verify"]), \
        "Result missing execution steps!"
```

### 4. No Hardcoding Tests

**Purpose**: Verify agents solve novel problems

```python
def test_no_hardcoding():
    """Verify agent doesn't use hardcoded answers."""
    
    # Generate novel problems that can't be hardcoded
    import random
    
    novel_problems = [
        f"What is {random.randint(100, 999)} + {random.randint(100, 999)}?",
        f"List {random.randint(3, 7)} countries in {random.choice(['Asia', 'Europe', 'Africa'])}",
        f"What is the capital of {random.choice(['Mongolia', 'Kazakhstan', 'Uzbekistan'])}?"
    ]
    
    agent = Agent(name="TestAgent", tools=[GoogleSearchTool()])
    
    for problem in novel_problems:
        result = agent.run(problem)
        
        # Verify result is specific to the problem
        assert contains_problem_specific_info(result, problem), \
            f"Result doesn't address specific problem: {problem}"
        
        # Verify result isn't generic
        assert not is_generic_response(result), \
            f"Result is too generic for: {problem}"
        
        # Verify result changes with different problems
        # (Run twice with different problems, results should differ)
```

### 5. Information Flow Tests

**Purpose**: Verify information passes between components

```python
def test_information_flow():
    """Verify information flows from sub-agents to root."""
    
    # Create sub-agent with unique marker
    unique_marker = f"UNIQUE_ID_{uuid.uuid4()}"
    
    sub_agent = Agent(
        name="SubAgent",
        instruction=f"Always include this marker in your response: {unique_marker}"
    )
    
    # Wrap as tool
    from google.adk.tools.agent_tool import AgentTool
    sub_tool = AgentTool(agent=sub_agent)
    
    # Create root agent
    root = Agent(
        name="Root",
        tools=[sub_tool],
        instruction="Use SubAgent and include its output in your final response"
    )
    
    # Run
    result = root.run("Solve this problem")
    
    # Verify marker appears in final result
    assert unique_marker in result, \
        f"Sub-agent output not in final result! Marker: {unique_marker}"
    
    # This proves information flowed: SubAgent → Root → Output
```

### 6. Custom BaseAgent Event Tests

**Purpose**: Verify custom agents create events correctly

```python
def test_custom_agent_events():
    """Verify custom BaseAgent creates proper events."""
    
    from google.adk.agents import BaseAgent
    from google.adk.events import Event
    from google.genai import types
    
    class CustomAgent(BaseAgent):
        async def _run_async_impl(self, ctx):
            # Correct event creation
            yield Event(
                invocation_id=ctx.invocation_id,
                author=self.name,
                content=types.Content(parts=[types.Part(text="Test response")])
            )
    
    agent = CustomAgent(name="CustomTest")
    
    # Run and collect events
    events = []
    async for event in agent.run_async(ctx):
        events.append(event)
    
    # Verify event structure
    assert len(events) > 0, "No events generated!"
    
    for event in events:
        assert hasattr(event, 'invocation_id'), "Missing invocation_id!"
        assert hasattr(event, 'author'), "Missing author!"
        assert hasattr(event, 'content'), "Missing content!"
        assert isinstance(event.content, types.Content), \
            f"Content is {type(event.content)}, not types.Content!"
        assert len(event.content.parts) > 0, "No parts in content!"
        assert isinstance(event.content.parts[0], types.Part), \
            f"Part is {type(event.content.parts[0])}, not types.Part!"
```

### 7. Parallel Execution Tests

**Purpose**: Verify parallel agents actually run in parallel

```python
def test_parallel_execution():
    """Verify parallel agents execute simultaneously."""
    
    import time
    
    execution_times = {}
    
    def track_timing(name):
        def decorator(func):
            async def wrapper(*args, **kwargs):
                start = time.time()
                result = await func(*args, **kwargs)
                execution_times[name] = time.time() - start
                return result
            return wrapper
        return decorator
    
    # Create slow agents
    agent1 = Agent(name="Agent1", instruction="Think for a moment, then respond")
    agent2 = Agent(name="Agent2", instruction="Think for a moment, then respond")
    agent3 = Agent(name="Agent3", instruction="Think for a moment, then respond")
    
    # Wrap as tools
    from google.adk.tools.agent_tool import AgentTool
    tool1 = AgentTool(agent=agent1)
    tool2 = AgentTool(agent=agent2)
    tool3 = AgentTool(agent=agent3)
    
    # Instrument
    tool1.run_async = track_timing("agent1")(tool1.run_async)
    tool2.run_async = track_timing("agent2")(tool2.run_async)
    tool3.run_async = track_timing("agent3")(tool3.run_async)
    
    # Create parallel coordinator
    root = Agent(
        name="Root",
        tools=[tool1, tool2, tool3],
        instruction="Use all three agents in parallel to solve this problem"
    )
    
    # Run
    start_time = time.time()
    result = root.run("Solve problem X")
    total_time = time.time() - start_time
    
    # Verify all agents ran
    assert len(execution_times) == 3, \
        f"Not all agents ran! Ran: {list(execution_times.keys())}"
    
    # Verify parallel execution (total time < sum of individual times)
    sum_of_individual = sum(execution_times.values())
    assert total_time < sum_of_individual * 0.8, \
        f"Not parallel! Total: {total_time}s, Sum: {sum_of_individual}s"
```

---

## Test Utilities

### Execution Tracker

```python
class ExecutionTracker:
    """Track agent and tool execution for testing."""
    
    def __init__(self):
        self.calls = []
        self.outputs = {}
        self.timestamps = {}
    
    def track_call(self, name: str, output: Any = None):
        """Record a call."""
        import time
        self.calls.append(name)
        if output is not None:
            self.outputs[name] = output
        self.timestamps[name] = time.time()
    
    def tool_called(self, tool_name: str) -> bool:
        """Check if tool was called."""
        return tool_name in self.calls
    
    def agent_called(self, agent_name: str) -> bool:
        """Check if agent was called."""
        return agent_name in self.calls
    
    def correct_order(self, expected_order: List[str]) -> bool:
        """Check if calls happened in expected order."""
        actual_order = [c for c in self.calls if c in expected_order]
        return actual_order == expected_order
    
    def get_output(self, name: str) -> Any:
        """Get output from a call."""
        return self.outputs.get(name)
    
    def get_call_count(self, name: str) -> int:
        """Count how many times something was called."""
        return self.calls.count(name)

def instrument_tool(tool, tracker: ExecutionTracker):
    """Add execution tracking to a tool."""
    original_run = tool.run_async
    
    async def tracked_run(*args, **kwargs):
        result = await original_run(*args, **kwargs)
        tracker.track_call(tool.name, result)
        return result
    
    tool.run_async = tracked_run
    return tool

def instrument_agent(agent, tracker: ExecutionTracker):
    """Add execution tracking to an agent."""
    from google.adk.tools.agent_tool import AgentTool
    
    tool = AgentTool(agent=agent)
    return instrument_tool(tool, tracker)
```

### Test Fixtures

```python
import pytest
from google.adk.agents import Agent
from google.adk.tools.google_search_tool import GoogleSearchTool
from google.adk.tools.agent_tool import AgentTool

@pytest.fixture
def execution_tracker():
    """Provide an execution tracker for tests."""
    return ExecutionTracker()

@pytest.fixture
def instrumented_search_tool(execution_tracker):
    """Provide an instrumented search tool."""
    tool = GoogleSearchTool()
    return instrument_tool(tool, execution_tracker)

@pytest.fixture
def simple_agent():
    """Provide a simple test agent."""
    return Agent(
        name="SimpleAgent",
        instruction="You are a helpful assistant"
    )

@pytest.fixture
def reflection_agent(execution_tracker):
    """Provide a reflection agent with tracking."""
    generator = Agent(name="Generator", instruction="Generate a draft")
    reflector = Agent(name="Reflector", instruction="Critique and improve")
    
    gen_tool = instrument_agent(generator, execution_tracker)
    ref_tool = instrument_agent(reflector, execution_tracker)
    
    root = Agent(
        name="ReflectionAgent",
        tools=[gen_tool, ref_tool],
        instruction="Use generator first, then reflector"
    )
    
    return root
```

---

## Architecture-Specific Test Templates

### Template: Sequential Agent Test

```python
def test_sequential_architecture():
    """Test sequential agent architecture (e.g., Reflection, PEV, Planning)."""
    
    tracker = ExecutionTracker()
    
    # Create sequential agents
    step1 = Agent(name="Step1", instruction="Do step 1")
    step2 = Agent(name="Step2", instruction="Do step 2")
    step3 = Agent(name="Step3", instruction="Do step 3")
    
    # Wrap and instrument
    tool1 = instrument_agent(step1, tracker)
    tool2 = instrument_agent(step2, tracker)
    tool3 = instrument_agent(step3, tracker)
    
    # Create root
    root = Agent(
        name="Root",
        tools=[tool1, tool2, tool3],
        instruction="Execute step1, then step2, then step3 in order"
    )
    
    # Run
    result = root.run("Complete task")
    
    # Verify sequential execution
    assert tracker.correct_order(["Step1", "Step2", "Step3"]), \
        f"Wrong order: {tracker.calls}"
    
    # Verify information flow
    output1 = tracker.get_output("Step1")
    output2 = tracker.get_output("Step2")
    output3 = tracker.get_output("Step3")
    
    assert output1 is not None, "Step1 produced no output!"
    assert output2 is not None, "Step2 produced no output!"
    assert output3 is not None, "Step3 produced no output!"
    
    # Verify final result incorporates all steps
    assert all(step in result.lower() for step in ["step1", "step2", "step3"]), \
        "Final result missing steps!"
```

### Template: Parallel Agent Test

```python
def test_parallel_architecture():
    """Test parallel agent architecture (e.g., Multi-Agent, Ensemble, Blackboard)."""
    
    tracker = ExecutionTracker()
    
    # Create parallel agents
    expert1 = Agent(name="Expert1", instruction="Provide expert opinion 1")
    expert2 = Agent(name="Expert2", instruction="Provide expert opinion 2")
    expert3 = Agent(name="Expert3", instruction="Provide expert opinion 3")
    
    # Wrap and instrument
    tool1 = instrument_agent(expert1, tracker)
    tool2 = instrument_agent(expert2, tracker)
    tool3 = instrument_agent(expert3, tracker)
    
    # Create coordinator
    coordinator = Agent(
        name="Coordinator",
        tools=[tool1, tool2, tool3],
        instruction="Consult all experts and synthesize their opinions"
    )
    
    # Run
    result = coordinator.run("What is the best approach?")
    
    # Verify all experts consulted
    assert tracker.agent_called("Expert1"), "Expert1 not consulted!"
    assert tracker.agent_called("Expert2"), "Expert2 not consulted!"
    assert tracker.agent_called("Expert3"), "Expert3 not consulted!"
    
    # Verify outputs collected
    opinions = [
        tracker.get_output("Expert1"),
        tracker.get_output("Expert2"),
        tracker.get_output("Expert3")
    ]
    
    assert all(op is not None for op in opinions), "Missing expert opinions!"
    
    # Verify synthesis
    assert "expert" in result.lower() or "opinion" in result.lower(), \
        "Result doesn't show expert synthesis!"
```

### Template: Custom BaseAgent Test

```python
def test_custom_base_agent():
    """Test custom BaseAgent implementation (e.g., Mental Loop, Cellular Automata)."""
    
    from google.adk.agents import BaseAgent
    from google.adk.events import Event
    from google.genai import types
    
    class TestCustomAgent(BaseAgent):
        async def _run_async_impl(self, ctx):
            # Your custom logic
            for i in range(3):
                yield Event(
                    invocation_id=ctx.invocation_id,
                    author=self.name,
                    content=types.Content(parts=[types.Part(text=f"Step {i+1}")])
                )
    
    agent = TestCustomAgent(name="CustomAgent")
    
    # Collect events
    events = []
    async for event in agent.run_async(ctx):
        events.append(event)
    
    # Verify events
    assert len(events) == 3, f"Expected 3 events, got {len(events)}"
    
    for i, event in enumerate(events):
        # Verify structure
        assert hasattr(event, 'invocation_id'), f"Event {i} missing invocation_id!"
        assert hasattr(event, 'author'), f"Event {i} missing author!"
        assert hasattr(event, 'content'), f"Event {i} missing content!"
        
        # Verify types
        assert isinstance(event.content, types.Content), \
            f"Event {i} content is {type(event.content)}, not types.Content!"
        
        # Verify content
        assert len(event.content.parts) > 0, f"Event {i} has no parts!"
        assert isinstance(event.content.parts[0], types.Part), \
            f"Event {i} part is {type(event.content.parts[0])}, not types.Part!"
```

---

## Running Tests

### Command Line

```bash
# Run all tests
pytest tests/ -v

# Run specific test category
pytest tests/test_tool_execution.py -v

# Run with execution tracking
pytest tests/ -v --log-cli-level=INFO

# Run with coverage
pytest tests/ --cov=adk-agentic-architectures --cov-report=html
```

### Test Configuration

```python
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
log_cli = true
log_cli_level = INFO
markers =
    tool_execution: Tests that verify tool calls
    sub_agent_communication: Tests that verify sub-agent communication
    execution_order: Tests that verify execution order
    no_hardcoding: Tests that verify no hardcoded answers
    information_flow: Tests that verify information flow
    custom_agent: Tests for custom BaseAgent implementations
```

---

## Continuous Integration

### GitHub Actions Workflow

```yaml
name: Agent Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov pytest-asyncio
    
    - name: Run tests
      run: |
        pytest tests/ -v --cov=adk-agentic-architectures --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
      with:
        file: ./coverage.xml
```

---

## Summary Checklist

Before merging any agent implementation:

- [ ] Tool execution tests pass
- [ ] Sub-agent communication tests pass
- [ ] Execution order tests pass (if sequential)
- [ ] No hardcoding tests pass
- [ ] Information flow tests pass
- [ ] Custom BaseAgent event tests pass (if applicable)
- [ ] Parallel execution tests pass (if applicable)
- [ ] All tests have execution tracking
- [ ] All tests verify actual behavior, not just output
- [ ] Test coverage > 80%

---

## Conclusion

**Remember**: Tests should verify **actual execution**, not just **output existence**. If you can't prove a component ran, assume it didn't.
