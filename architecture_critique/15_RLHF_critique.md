# Critique for 15_RLHF Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

The RLHF (Reinforcement Learning from Human Feedback) architecture requires:

### Core Pattern
Draft → [Critique → Revise] in a loop until quality threshold or max iterations

### Correct ADK Implementation

**Use**: `SequentialAgent` containing `LoopAgent` with nested `SequentialAgent`

```python
# Pattern that works:
draft_agent = Agent(name="Draft", instruction="Generate initial draft", output_key="draft")

critic_agent = Agent(name="Critic", instruction="Critique the draft: {draft}", output_key="critique")

revise_agent = Agent(name="Revise", instruction="Revise draft using critique", output_key="draft")

inner_cycle = SequentialAgent(
    name="CriticRevise",
    sub_agents=[critic_agent, revise_agent]
)

root_agent = SequentialAgent(
    name="RLHF",
    sub_agents=[
        draft_agent,
        LoopAgent(name="refinement", sub_agents=[inner_cycle], max_iterations=3)
    ]
)
```

## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Sub-Agent Communication Failure

**Applies to this architecture**: YES - CRITICAL

**Problem**: Draft → Critic → Revise information flow is broken. Critic doesn't receive draft, Revise doesn't receive critique.

**Root Cause**: SequentialAgent with sub-agents doesn't enable information flow.

**Solution**: Wrap sub-agents with AgentTool:

```python
from google.adk.tools.agent_tool import AgentTool

draft_tool = AgentTool(agent=draft_agent)
critic_tool = AgentTool(agent=critic_agent)
revise_tool = AgentTool(agent=revise_agent)

rlhf_coordinator = Agent(
    name="RLHFCoordinator",
    tools=[draft_tool, critic_tool, revise_tool],
    instruction="""
    You coordinate the RLHF feedback loop.
    
    Process:
    1. Use draft_tool to generate initial draft
    2. Use critic_tool to critique the draft
    3. Use revise_tool with the critique to improve the draft
    4. Repeat steps 2-3 up to 3 times or until quality is high
    5. Return the final revised draft
    """
)
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Feedback Loop Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify that revisions actually improve based on critique feedback.

**Solution**: Track improvement across iterations:

```python
def test_rlhf_improvement():
    """Verify RLHF improves output quality."""
    
    tracker = ExecutionTracker()
    
    # Instrument all agents
    draft_tool = instrument_agent(draft_agent, tracker)
    critic_tool = instrument_agent(critic_agent, tracker)
    revise_tool = instrument_agent(revise_agent, tracker)
    
    # Run
    result = agent.run("Write an essay about AI")
    
    # Verify multiple iterations
    critic_calls = tracker.get_call_count("Critic")
    revise_calls = tracker.get_call_count("Reviser")
    
    assert critic_calls > 1, "No feedback loop - critic called once!"
    assert revise_calls > 1, "No revisions - reviser called once!"
    
    # Verify improvement (later revisions reference earlier critiques)
    all_critiques = [tracker.get_output(f"Critic_{i}") for i in range(critic_calls)]
    all_revisions = [tracker.get_output(f"Reviser_{i}") for i in range(revise_calls)]
    
    # Check that revisions incorporate critique feedback
    for i, (critique, revision) in enumerate(zip(all_critiques, all_revisions)):
        assert has_overlap(critique, revision), \
            f"Revision {i} doesn't incorporate critique feedback!"
```

**Priority**: 🔴 HIGH

### ❌ Issue 3: Loop Termination Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify loop terminates appropriately (quality threshold or max iterations).

**Solution**: Track loop termination criteria.

**Priority**: 🟡 MEDIUM

## Required Changes

### Priority: 🔴 HIGH

1. **Wrap Sub-Agents with AgentTool** (2-3 hours)
2. **Verify Feedback Loop** (2-3 hours)
3. **Track Quality Improvement** (1-2 hours)
4. **Verify Loop Termination** (1-2 hours)
5. **Add Comprehensive Tests** (2-3 hours)

**Total Estimated Effort**: 8-13 hours

## Architectural Assessment

- **❌ Current Pattern**: Uses SequentialAgent (broken communication)
- **✅ Required Pattern**: Use AgentTool wrapper with coordinator
- **⚠️ Feedback Loop**: Not verified
- **⚠️ Quality Improvement**: Not verified

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**

**Priority**: 🔴 **HIGH** - Core feedback loop is broken

**Estimated Effort**: 8-13 hours

## Conclusion

The `15_RLHF` agent has **critical architectural flaws**:

1. **Sub-agents don't communicate** - Draft doesn't reach Critic, critique doesn't reach Reviser
2. **Feedback loop not verified** - Can't confirm revisions improve
3. **Quality improvement not tracked** - Can't measure progress

**This is a HIGH PRIORITY fix** - the feedback loop is the core of RLHF and it's currently broken.

## References

- See: `GAIA_LEARNINGS.md` - Section 1: Sub-Agent Communication
- See: `TESTING_GUIDE.md` - Sequential Agent Test Template
- See: `ARCHITECTURE_FIX_SUMMARY.md` - Sequential Architectures