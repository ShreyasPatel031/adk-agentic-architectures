# Critique for 17_Reflexive_Metacognitive Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

Current implementation has import errors: `No module named 'google.adk.runtime'`

### Correct Implementation Required

The Reflexive Metacognitive architecture analyzes queries and routes based on confidence.

### Core Pattern
Self-Check → Route (if confident → direct answer, if uncertain → use tools, if risky → escalate)

### Correct ADK Implementation

**Use**: Custom BaseAgent with conditional routing

```python
from google.adk.agents import BaseAgent, Agent
from google.adk.agents.invocation_context import InvocationContext  # NOT google.adk.runtime
from google.adk.events import Event
from google.genai import types

class SelfCheckAgent(BaseAgent):
    name: str = "self_check"
    
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        # Compute confidence (0.0 to 1.0)
        confidence = 0.72  # Replace with actual scoring logic
        ctx.session.state["confidence"] = confidence
        
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            content=types.Content(parts=[types.Part(text=f"confidence={confidence}")])
        )

class ConditionalRouter(BaseAgent):
    name: str = "router"
    safe_agent: Agent
    risky_agent: Agent
    threshold: float = 0.6
    
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        conf = ctx.session.state.get("confidence", 0.0)
        
        # Programmatic routing
        chosen = self.risky_agent if conf >= self.threshold else self.safe_agent
        
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            content=types.Content(parts=[types.Part(text=f"Routing to {chosen.name}")])
        )
        
        # Delegate to chosen agent
        async for event in chosen.run_async(ctx):
            yield event

# Create sub-agents
safe = Agent(name="SafePath", model="gemini-2.5-flash-lite", instruction="Conservative response")
risky = Agent(name="RiskyPath", model="gemini-2.5-flash-lite", instruction="Aggressive response", tools=[google_search])

# Assemble
from google.adk.agents import SequentialAgent
root_agent = SequentialAgent(
    name="Reflexive",
    sub_agents=[
        SelfCheckAgent(),
        ConditionalRouter(safe_agent=safe, risky_agent=risky, threshold=0.6)
    ]
)
```

## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Custom BaseAgent Event Creation Error

**Applies to this architecture**: YES - CRITICAL

**Problem**: Custom BaseAgents (`SelfCheckAgent`, `ConditionalRouter`) likely create Events incorrectly.

**Error**: `TypeError: object of type 'NoneType' has no len()`

**Solution**: Fix Event creation (shown in code above):

```python
from google.genai import types

# ❌ WRONG
# yield Event(
#     author=self.name,
#     content={"parts": [{"text": "response"}]}
# )

# ✅ CORRECT
yield Event(
    invocation_id=ctx.invocation_id,
    author=self.name,
    content=types.Content(parts=[types.Part(text="response")])
)
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Meta-Cognitive Routing Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify routing decisions are based on actual confidence scores.

**Solution**: Track routing decisions:

```python
def test_metacognitive_routing():
    """Verify routing based on confidence."""
    
    routing_decisions = []
    
    # Instrument router
    original_run = router._run_async_impl
    async def tracked_run(ctx):
        confidence = ctx.session.state.get("confidence", 0.0)
        async for event in original_run(ctx):
            if hasattr(event, 'content') and event.content:
                routing_decisions.append({
                    'confidence': confidence,
                    'route': event.content.parts[0].text
                })
            yield event
    router._run_async_impl = tracked_run
    
    # Test with high confidence input
    result_high = agent.run("Simple question")
    
    # Test with low confidence input
    result_low = agent.run("Complex ambiguous question")
    
    # Verify different routes taken
    assert len(routing_decisions) == 2, "Expected 2 routing decisions!"
    
    # Verify routing logic
    high_conf_route = routing_decisions[0]['route']
    low_conf_route = routing_decisions[1]['route']
    
    assert high_conf_route != low_conf_route, \
        "Same route taken for different confidence levels!"
```

**Priority**: 🔴 HIGH

### ❌ Issue 3: Confidence Scoring Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify confidence scores are meaningful.

**Solution**: Verify confidence calculation:

```python
def test_confidence_scoring():
    """Verify confidence scores are reasonable."""
    
    confidence_scores = []
    
    # Instrument self-check
    original_run = self_check._run_async_impl
    async def tracked_run(ctx):
        async for event in original_run(ctx):
            conf = ctx.session.state.get("confidence", 0.0)
            confidence_scores.append(conf)
            yield event
    self_check._run_async_impl = tracked_run
    
    # Test multiple queries
    queries = [
        "What is 2+2?",  # High confidence expected
        "Explain quantum entanglement",  # Medium confidence
        "Predict the future",  # Low confidence
    ]
    
    for query in queries:
        agent.run(query)
    
    # Verify scores are in valid range
    assert all(0.0 <= score <= 1.0 for score in confidence_scores), \
        "Confidence scores out of range!"
    
    # Verify scores vary (not all the same)
    assert len(set(confidence_scores)) > 1, \
        "All confidence scores are identical!"
```

**Priority**: 🟡 MEDIUM

## Required Changes

### Priority: 🟡 MEDIUM (but Event fix is critical)

1. **Fix Event Creation** (1 hour) - 🔴 CRITICAL
2. **Verify Routing Logic** (2-3 hours)
3. **Verify Confidence Scoring** (2-3 hours)
4. **Add Comprehensive Tests** (2-3 hours)

**Total Estimated Effort**: 7-10 hours

## Architectural Assessment

- **❌ Event Creation**: Uses incorrect Event format
- **⚠️ Routing Logic**: Not verified
- **⚠️ Confidence Scoring**: Not verified
- **⚠️ Testing**: Needs comprehensive verification

## Migration Status

**Status**: 🔴 **REQUIRES EVENT FIX** (then 🟡 MEDIUM priority for other fixes)

**Priority**: 🟡 **MEDIUM** overall, but Event fix is 🔴 **CRITICAL**

**Estimated Effort**: 7-10 hours

## Conclusion

The `17_reflexive_metacognitive` agent has **Event creation error** that must be fixed:

1. **Event creation is broken** - Will cause TypeError (🔴 CRITICAL)
2. **Routing logic not verified** - Can't confirm intelligent routing (🔴 HIGH)
3. **Confidence scoring not verified** - Can't confirm meaningful scores (🟡 MEDIUM)

**Fix Event creation immediately**, then verify routing and confidence logic.

## References

- See: `GAIA_LEARNINGS.md` - Section 6: Custom BaseAgent Events
- See: `TESTING_GUIDE.md` - Custom BaseAgent Test Template
- See: `CRITICAL_FIXES.md` - Event Creation Pattern
- See: `ARCHITECTURE_FIX_SUMMARY.md` - Custom BaseAgent Architectures