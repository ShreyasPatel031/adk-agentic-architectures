# Architecture Critique Update Template

**Purpose**: Template for updating all architecture critiques with GAIA learnings  
**Apply to**: All 16 remaining critiques (02-17)  

---

## Template Structure

### Section 1: Keep Original Analysis
```markdown
# Critique for XX_architecture Agent (V4 - Post-GAIA Analysis)

## Implementation Analysis

[Keep original implementation description]
```

### Section 2: Add Critical Issues

```markdown
## Critical Issues Discovered (GAIA Project)

### Issue 1: [Primary Issue for This Architecture]

**Applies to this architecture**: [YES/NO/MAYBE]

**Problem**: [Specific problem description]

**Evidence**: [Code example showing the problem]

**Solution**: [Code example showing the fix]

### Issue 2: [Secondary Issue]

[Same structure]
```

### Section 3: Add Required Changes

```markdown
## Required Changes

### Priority: [HIGH/MEDIUM/LOW]

1. **[Change 1]**
   - Current: [What it does now]
   - Required: [What it should do]
   - Effort: [Hours estimate]

2. **[Change 2]**
   [Same structure]

### Code Updates Required

```python
# Example of required fix
```
```

### Section 4: Update Assessment

```markdown
## Architectural Assessment

- **Current Pattern**: [Description]
- **Issues Found**: [List of issues]
- **Required Pattern**: [Corrected pattern]
- **Testing Status**: [Current test status]

## Migration Status

**Status**: ⚠️ **REQUIRES FIXES** / ✅ **MINOR FIXES** / 🔴 **MAJOR FIXES**

**Priority**: [HIGH/MEDIUM/LOW]

**Estimated Effort**: [X-Y hours]

## Conclusion

[Updated conclusion with findings]

## References

- See: `GAIA_LEARNINGS.md` - [Relevant section]
- See: `TESTING_GUIDE.md` - [Relevant template]
- See: `ARCHITECTURE_FIX_SUMMARY.md` - [Architecture entry]
```

---

## Architecture-Specific Mappings

### Sequential Architectures (Need AgentTool)

**Architectures**: 01_reflection, 04_planning, 06_PEV, 08_episodic, 15_RLHF

**Primary Issue**: Sub-agent communication failure

**Template**:
```markdown
### ❌ Issue 1: Sub-Agent Communication Failure

**Applies to this architecture**: YES

**Problem**: Sub-agents don't communicate - [Agent1] output not received by [Agent2]

**Root Cause**: SequentialAgent treats sub-agents as independent units

**Solution**: Wrap sub-agents with AgentTool

```python
from google.adk.tools.agent_tool import AgentTool

agent1_tool = AgentTool(agent=agent1)
agent2_tool = AgentTool(agent=agent2)

root = Agent(
    name="RootAgent",
    tools=[agent1_tool, agent2_tool],
    instruction="Use agent1_tool first, then agent2_tool with results"
)
```

**Priority**: 🔴 HIGH
```

### Parallel Architectures (Need AgentTool)

**Architectures**: 05_multi_agent, 07_blackboard, 09_tree_of_thoughts, 11_meta_controller, 13_ensemble

**Primary Issue**: Sub-agent communication failure + result aggregation

**Template**:
```markdown
### ❌ Issue 1: Parallel Sub-Agent Communication Failure

**Applies to this architecture**: YES

**Problem**: Parallel sub-agents don't return results to coordinator

**Root Cause**: ParallelAgent doesn't aggregate sub-agent outputs

**Solution**: Wrap all sub-agents with AgentTool

```python
from google.adk.tools.agent_tool import AgentTool

expert1_tool = AgentTool(agent=expert1)
expert2_tool = AgentTool(agent=expert2)
expert3_tool = AgentTool(agent=expert3)

coordinator = Agent(
    name="Coordinator",
    tools=[expert1_tool, expert2_tool, expert3_tool],
    instruction="Consult all experts and synthesize their opinions"
)
```

**Priority**: 🔴 HIGH
```

### Custom BaseAgent Architectures (Need Event Fix)

**Architectures**: 06_PEV, 07_blackboard, 10_mental_loop, 11_meta_controller, 14_dry_run, 16_cellular_automata, 17_reflexive_metacognitive

**Primary Issue**: Custom BaseAgent Event creation

**Template**:
```markdown
### ❌ Issue 1: Custom BaseAgent Event Creation Error

**Applies to this architecture**: YES

**Problem**: Events created with dicts instead of types.Content

**Error**: `TypeError: object of type 'NoneType' has no len()`

**Solution**: Use proper Event structure

```python
from google.genai import types

# ❌ WRONG
yield Event(
    author=self.name,
    content={"parts": [{"text": "response"}]}
)

# ✅ CORRECT
yield Event(
    invocation_id=ctx.invocation_id,
    author=self.name,
    content=types.Content(parts=[types.Part(text="response")])
)
```

**Priority**: 🔴 HIGH
```

### Single Agent Architectures (Need Tool Verification)

**Architectures**: 02_tool_use, 03_ReAct, 12_graph

**Primary Issue**: Tool calling not verified

**Template**:
```markdown
### ❌ Issue 1: Tool Calling Not Verified

**Applies to this architecture**: YES

**Problem**: Tools may not be called even if configured

**Solution**: Add execution logging

```python
def add_logging(tool):
    original_run = tool.run_async
    async def logged_run(*args, **kwargs):
        logger.info(f"🔧 {tool.name} START")
        result = await original_run(*args, **kwargs)
        logger.info(f"✅ {tool.name} END")
        return result
    tool.run_async = logged_run
    return tool

my_tool = add_logging(MyTool())
```

**Priority**: 🟡 MEDIUM
```

---

## Quick Update Checklist

For each architecture critique:

- [ ] Read original critique
- [ ] Identify architecture type (Sequential/Parallel/Custom/Single)
- [ ] Apply relevant issue templates
- [ ] Add required changes section
- [ ] Update architectural assessment
- [ ] Update migration status
- [ ] Add references to GAIA docs
- [ ] Verify code examples are correct
- [ ] Check priority and effort estimates

---

## Batch Update Order

### Phase 1: High Priority Multi-Agent (4-6 hours)
1. 04_planning_critique.md
2. 05_multi_agent_critique.md
3. 06_PEV_critique.md
4. 07_blackboard_critique.md

### Phase 2: Advanced Patterns (3-4 hours)
5. 09_tree_of_thoughts_critique.md
6. 11_meta_controller_critique.md
7. 13_ensemble_critique.md
8. 15_RLHF_critique.md

### Phase 3: Single Agent & Custom (2-3 hours)
9. 02_tool_use_critique.md
10. 03_ReAct_critique.md
11. 10_mental_loop_critique.md
12. 14_dry_run_critique.md
13. 17_reflexive_metacognitive_critique.md

### Phase 4: Specialized (1-2 hours)
14. 08_episodic_with_semantic_critique.md
15. 12_graph_critique.md
16. 16_cellular_automata_critique.md

**Total Time**: 10-15 hours

---

## Automation Possibility

Consider creating a script to automate the updates:

```python
# update_critiques.py
import os
import re

CRITIQUE_DIR = "architecture_critique"
ARCHITECTURES = {
    "02_tool_use": {"type": "single", "priority": "MEDIUM"},
    "03_ReAct": {"type": "single", "priority": "MEDIUM"},
    # ... etc
}

def update_critique(arch_name, arch_info):
    file_path = f"{CRITIQUE_DIR}/{arch_name}_critique.md"
    
    # Read original
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Insert GAIA issues section
    issues_section = generate_issues_section(arch_info)
    updated_content = insert_after_implementation(content, issues_section)
    
    # Write back
    with open(file_path, 'w') as f:
        f.write(updated_content)

# Run for all architectures
for arch, info in ARCHITECTURES.items():
    update_critique(arch, info)
```

---

## Summary

This template provides a consistent structure for updating all architecture critiques with GAIA learnings while preserving original analysis and adding actionable fix guidance.
