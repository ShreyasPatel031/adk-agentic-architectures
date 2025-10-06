# Critique for 07_blackboard Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

The `07_blackboard` agent correctly implements the blackboard architecture using a custom `BlackboardAgent` that inherits from ADK's `BaseAgent`.

The architecture is as follows:
- The `blackboard_agent.py` file defines a `BlackboardAgent(BaseAgent)` class.
- The agent's `_run_async_impl` method contains the core logic:
    1. It initializes a `blackboard` dictionary in the session state.
    2. It enters a loop, first calling the `Controller` agent.
    3. The `Controller`'s output is used to dynamically select the next specialist agent to run.
    4. After the specialist runs, its output is written back to the shared `blackboard` in the state.
    5. The loop continues until the `Controller` outputs "FINISH".
- The `blackboard_agent.yaml` is marked with `architecture: custom` and defines the `Controller` and the pool of available specialists.

## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Custom BaseAgent Event Creation Error

**Applies to this architecture**: YES - CRITICAL

**Problem**: The custom `BlackboardAgent` likely creates Events incorrectly, causing silent failures.

**Error**: `TypeError: object of type 'NoneType' has no len()`

**Solution**: Fix Event creation in BlackboardAgent:

```python
from google.genai import types

class BlackboardAgent(BaseAgent):
    async def _run_async_impl(self, ctx):
        # Initialize blackboard
        blackboard = {}
        
        while True:
            # Call controller
            controller_output = await self.controller.run_async(ctx)
            
            if "FINISH" in controller_output:
                break
            
            # Select and call specialist
            specialist = self.select_specialist(controller_output)
            specialist_output = await specialist.run_async(ctx)
            
            # Update blackboard
            blackboard[specialist.name] = specialist_output
            
            # ❌ WRONG
            # yield Event(
            #     author=self.name,
            #     content={"parts": [{"text": specialist_output}]}
            # )
            
            # ✅ CORRECT
            yield Event(
                invocation_id=ctx.invocation_id,
                author=self.name,
                content=types.Content(parts=[types.Part(text=specialist_output)])
            )
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Specialist Communication Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify specialists are actually called or that their outputs reach the blackboard.

**Solution**: Add execution tracking:

```python
def test_blackboard_specialist_calls():
    """Verify all specialists contribute to blackboard."""
    
    tracker = ExecutionTracker()
    
    # Instrument all specialists
    for specialist in agent.specialists:
        instrument_agent(specialist, tracker)
    
    # Run
    result = agent.run("Complex problem requiring multiple specialists")
    
    # Verify multiple specialists called
    specialist_calls = [name for name in tracker.calls if name != "Controller"]
    assert len(specialist_calls) > 1, f"Only {len(specialist_calls)} specialists called!"
    
    # Verify blackboard updated
    for specialist_name in specialist_calls:
        output = tracker.get_output(specialist_name)
        assert output is not None, f"{specialist_name} produced no output!"
```

**Priority**: 🔴 HIGH

### ❌ Issue 3: Controller Logic Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify Controller is making intelligent specialist selections.

**Solution**: Verify Controller decision-making:

```python
def test_blackboard_controller_logic():
    """Verify Controller makes appropriate specialist selections."""
    
    tracker = ExecutionTracker()
    
    # Track Controller decisions
    controller_decisions = []
    
    original_run = agent.controller.run_async
    async def tracked_run(*args, **kwargs):
        result = await original_run(*args, **kwargs)
        controller_decisions.append(result)
        return result
    agent.controller.run_async = tracked_run
    
    # Run
    result = agent.run("Problem requiring specific specialist sequence")
    
    # Verify Controller made multiple decisions
    assert len(controller_decisions) > 1, "Controller made only one decision!"
    
    # Verify Controller eventually decides to finish
    assert any("FINISH" in decision for decision in controller_decisions), \
        "Controller never decided to finish!"
```

**Priority**: 🟡 MEDIUM

### ❌ Issue 4: Shared State Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify blackboard state is actually shared between specialists.

**Solution**: Verify shared state access:

```python
def test_blackboard_shared_state():
    """Verify specialists can access previous specialist outputs."""
    
    # This requires specialists to explicitly reference blackboard
    # Add logging to blackboard reads/writes
    
    blackboard_accesses = []
    
    def track_blackboard_access(operation, key, value=None):
        blackboard_accesses.append({
            'operation': operation,
            'key': key,
            'value': value
        })
    
    # Instrument blackboard
    original_setitem = agent.blackboard.__setitem__
    original_getitem = agent.blackboard.__getitem__
    
    agent.blackboard.__setitem__ = lambda k, v: (
        track_blackboard_access('write', k, v),
        original_setitem(k, v)
    )[1]
    
    agent.blackboard.__getitem__ = lambda k: (
        track_blackboard_access('read', k),
        original_getitem(k)
    )[1]
    
    # Run
    result = agent.run("Problem requiring specialist collaboration")
    
    # Verify blackboard was written to
    writes = [a for a in blackboard_accesses if a['operation'] == 'write']
    assert len(writes) > 0, "Blackboard never written to!"
    
    # Verify blackboard was read from (specialists accessing each other's work)
    reads = [a for a in blackboard_accesses if a['operation'] == 'read']
    assert len(reads) > 0, "Blackboard never read from!"
```

**Priority**: 🟡 MEDIUM

## Required Changes

### Priority: 🔴 HIGH

1. **Fix Custom BaseAgent Event Creation**
   - Current: Uses dict for Event content
   - Required: Use types.Content with invocation_id
   - Effort: 1-2 hours

2. **Verify Specialist Calls**
   - Current: Unknown if specialists are called
   - Required: Track all specialist invocations
   - Effort: 2-3 hours

3. **Verify Controller Logic**
   - Current: Unknown if Controller makes good decisions
   - Required: Track Controller decisions and specialist selections
   - Effort: 2-3 hours

4. **Verify Shared State**
   - Current: Unknown if blackboard is actually shared
   - Required: Track blackboard reads/writes
   - Effort: 2-3 hours

5. **Add Comprehensive Tests**
   - Current: Basic tests only
   - Required: Verify Events, specialists, Controller, shared state
   - Effort: 2-3 hours

**Total Estimated Effort**: 9-14 hours

### Code Updates Required

```python
# In blackboard_agent.py

from google.genai import types

class BlackboardAgent(BaseAgent):
    def __init__(self, controller, specialists, **kwargs):
        super().__init__(**kwargs)
        self.controller = controller
        self.specialists = {s.name: s for s in specialists}
        self.blackboard = {}
        self.iteration_count = 0
    
    async def _run_async_impl(self, ctx):
        """Run blackboard architecture with correct Event creation."""
        
        while self.iteration_count < 10:  # Max iterations
            self.iteration_count += 1
            logger.info(f"🔄 Blackboard iteration {self.iteration_count}")
            
            # Call controller
            controller_output = await self.controller.run_async(ctx)
            logger.info(f"🎯 Controller decision: {controller_output}")
            
            # Check for finish
            if "FINISH" in controller_output:
                logger.info("✅ Controller decided to finish")
                break
            
            # Select specialist
            specialist_name = self.parse_specialist_name(controller_output)
            if specialist_name not in self.specialists:
                logger.warning(f"⚠️ Unknown specialist: {specialist_name}")
                continue
            
            specialist = self.specialists[specialist_name]
            logger.info(f"🔧 Calling specialist: {specialist_name}")
            
            # Call specialist with blackboard context
            specialist_output = await specialist.run_async(ctx)
            
            # Update blackboard
            self.blackboard[specialist_name] = specialist_output
            logger.info(f"📝 Updated blackboard: {specialist_name}")
            
            # ✅ CORRECT Event creation
            yield Event(
                invocation_id=ctx.invocation_id,
                author=self.name,
                content=types.Content(parts=[types.Part(
                    text=f"Specialist {specialist_name} completed: {specialist_output}"
                )])
            )
        
        # Final synthesis
        final_result = self.synthesize_blackboard()
        
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            content=types.Content(parts=[types.Part(text=final_result)])
        )
```

## Architectural Assessment

- **Current Pattern**: Custom BaseAgent with dynamic specialist selection
- **❌ Event Creation**: Uses incorrect Event format
- **⚠️ Specialist Calls**: Not verified
- **⚠️ Controller Logic**: Not verified
- **⚠️ Shared State**: Not verified

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**

**Priority**: 🔴 **HIGH** - Event creation error + verification needed

**Estimated Effort**: 9-14 hours
- Fix Event creation (1-2h)
- Verify specialist calls (2-3h)
- Verify Controller logic (2-3h)
- Verify shared state (2-3h)
- Add comprehensive tests (2-3h)

## Conclusion

The `07_blackboard` agent has **sophisticated architecture** but **critical flaws** discovered during GAIA testing:

1. **Event creation is broken** - Will cause TypeError
2. **Specialist calls not verified** - Can't confirm they're invoked
3. **Controller logic not verified** - Can't confirm intelligent selection
4. **Shared state not verified** - Can't confirm blackboard is used

**This is a HIGH PRIORITY fix** - the Event creation must be fixed, and all execution must be verified.

## References

- See: `GAIA_LEARNINGS.md` - Section 6: Custom BaseAgent Event Problem
- See: `TESTING_GUIDE.md` - Template: Custom BaseAgent Test
- See: `CRITICAL_FIXES.md` - Event Creation Pattern
- See: `ARCHITECTURE_FIX_SUMMARY.md` - Custom BaseAgent Architectures