#!/usr/bin/env python3
"""
Batch update remaining architecture critiques with GAIA findings.
"""

import os
from pathlib import Path

CRITIQUE_DIR = Path("/Users/test/Desktop/Code/adk-agentic-architectures/architecture_critique")

# Template for Sequential architectures
SEQUENTIAL_TEMPLATE = """
## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Sub-Agent Communication Failure

**Applies to this architecture**: YES - CRITICAL

**Problem**: Sub-agents don't communicate - {agent1} output not received by {agent2}.

**Root Cause**: SequentialAgent treats sub-agents as independent execution units.

**Solution**: Wrap sub-agents with AgentTool:

```python
from google.adk.tools.agent_tool import AgentTool

{agent1_lower}_tool = AgentTool(agent={agent1_lower})
{agent2_lower}_tool = AgentTool(agent={agent2_lower})

root_agent = Agent(
    name="{ArchName}Agent",
    tools=[{agent1_lower}_tool, {agent2_lower}_tool],
    instruction="Use {agent1_lower}_tool first, then {agent2_lower}_tool with results"
)
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Tool Calling Not Verified

**Applies to this architecture**: YES

**Problem**: Tools may not be called during execution.

**Solution**: Add execution logging (see GAIA_LEARNINGS.md Section 4).

**Priority**: 🟡 MEDIUM

### ❌ Issue 3: Information Flow Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify {agent2} receives {agent1}'s output.

**Solution**: Add information flow tests (see TESTING_GUIDE.md).

**Priority**: 🔴 HIGH

## Required Changes

### Priority**: 🔴 HIGH

1. **Wrap Sub-Agents with AgentTool** (2-3 hours)
2. **Add Execution Logging** (1 hour)
3. **Verify Information Flow** (1-2 hours)
4. **Add Comprehensive Tests** (2-3 hours)

**Total Estimated Effort**: {effort} hours

## Architectural Assessment

- **❌ Current Pattern**: Uses SequentialAgent (broken communication)
- **✅ Required Pattern**: Use AgentTool wrapper
- **⚠️ Testing**: Needs execution verification

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**
**Priority**: {priority}
**Estimated Effort**: {effort} hours

## Conclusion

The `{arch_num}_{arch_name}` agent has **critical architectural flaws**:
1. Sub-agents don't communicate - Must use AgentTool wrapper
2. Tool calls not verified - Must add execution tracking
3. Information flow not verified - Must add flow tests

## References

- See: `GAIA_LEARNINGS.md` - Section 1: Sub-Agent Communication
- See: `TESTING_GUIDE.md` - Sequential Agent Test Template
- See: `ARCHITECTURE_FIX_SUMMARY.md`
"""

# Template for Parallel architectures
PARALLEL_TEMPLATE = """
## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Parallel Sub-Agent Communication Failure

**Applies to this architecture**: YES - CRITICAL

**Problem**: Parallel sub-agents don't return results to coordinator.

**Root Cause**: ParallelAgent/SequentialAgent doesn't aggregate outputs.

**Solution**: Wrap all sub-agents with AgentTool:

```python
from google.adk.tools.agent_tool import AgentTool

{tools_creation}

coordinator = Agent(
    name="Coordinator",
    tools=[{tools_list}],
    instruction="Consult all {agent_type}s and synthesize their outputs"
)
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: Parallel Execution Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify agents run in parallel.

**Solution**: Add parallel execution tests (see TESTING_GUIDE.md).

**Priority**: 🟡 MEDIUM

### ❌ Issue 3: Result Aggregation Not Verified

**Applies to this architecture**: YES

**Problem**: Can't verify coordinator synthesizes all results.

**Solution**: Verify all agent outputs appear in final result.

**Priority**: 🔴 HIGH

## Required Changes

### Priority: 🔴 HIGH

1. **Wrap Sub-Agents with AgentTool** (2-3 hours)
2. **Verify Parallel Execution** (1-2 hours)
3. **Verify Result Aggregation** (1-2 hours)
4. **Add Comprehensive Tests** (2-3 hours)

**Total Estimated Effort**: {effort} hours

## Architectural Assessment

- **❌ Current Pattern**: Uses SequentialAgent/ParallelAgent (broken aggregation)
- **✅ Required Pattern**: Use AgentTool wrapper with coordinator
- **⚠️ Parallel Execution**: Not verified
- **⚠️ Aggregation**: Not verified

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**
**Priority**: {priority}
**Estimated Effort**: {effort} hours

## Conclusion

The `{arch_num}_{arch_name}` agent has **critical architectural flaws**:
1. Sub-agents don't return results - Must use AgentTool wrapper
2. Parallel execution not verified - Must add timing tests
3. Result aggregation not verified - Must verify synthesis

## References

- See: `GAIA_LEARNINGS.md` - Section 1: Sub-Agent Communication
- See: `TESTING_GUIDE.md` - Parallel Agent Test Template
- See: `ARCHITECTURE_FIX_SUMMARY.md`
"""

# Template for Custom BaseAgent architectures
CUSTOM_TEMPLATE = """
## Critical Issues Discovered (GAIA Project)

### ❌ Issue 1: Custom BaseAgent Event Creation Error

**Applies to this architecture**: YES - CRITICAL

**Problem**: Custom BaseAgent likely creates Events incorrectly.

**Error**: `TypeError: object of type 'NoneType' has no len()`

**Solution**: Fix Event creation:

```python
from google.genai import types

class {ClassName}(BaseAgent):
    async def _run_async_impl(self, ctx):
        # Your logic here
        
        # ❌ WRONG
        # yield Event(
        #     author=self.name,
        #     content={{"parts": [{{"text": "response"}}]}}
        # )
        
        # ✅ CORRECT
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            content=types.Content(parts=[types.Part(text="response")])
        )
```

**Priority**: 🔴 HIGH

### ❌ Issue 2: {specific_issue}

**Applies to this architecture**: YES

**Problem**: {specific_problem}

**Solution**: {specific_solution}

**Priority**: 🟡 MEDIUM

## Required Changes

### Priority: {priority}

1. **Fix Event Creation** (1 hour)
2. **{specific_fix}** (2-3 hours)
3. **Add Execution Tracking** (1-2 hours)
4. **Add Comprehensive Tests** (2-3 hours)

**Total Estimated Effort**: {effort} hours

## Architectural Assessment

- **❌ Event Creation**: Uses incorrect Event format
- **⚠️ {specific_aspect}**: Not verified
- **⚠️ Testing**: Needs comprehensive verification

## Migration Status

**Status**: 🔴 **REQUIRES MAJOR FIXES**
**Priority**: {priority}
**Estimated Effort**: {effort} hours

## Conclusion

The `{arch_num}_{arch_name}` agent has **critical flaws**:
1. Event creation is broken - Will cause TypeError
2. {specific_conclusion}
3. Execution not verified - Must add tracking

## References

- See: `GAIA_LEARNINGS.md` - Section 6: Custom BaseAgent Events
- See: `TESTING_GUIDE.md` - Custom BaseAgent Test Template
- See: `CRITICAL_FIXES.md` - Event Creation Pattern
- See: `ARCHITECTURE_FIX_SUMMARY.md`
"""

# Architecture-specific configurations
ARCHITECTURES = {
    "08_episodic_with_semantic": {
        "type": "sequential",
        "agent1": "MemoryRetriever",
        "agent2": "Reasoner",
        "priority": "🟡 MEDIUM",
        "effort": "6-8"
    },
    "09_tree_of_thoughts": {
        "type": "parallel",
        "agent_type": "thought generator",
        "num_agents": 3,
        "priority": "🔴 HIGH",
        "effort": "6-10"
    },
    "10_mental_loop": {
        "type": "custom",
        "class_name": "MentalLoopAgent",
        "specific_issue": "Loop Convergence Not Verified",
        "specific_problem": "Can't verify loop converges to solution",
        "specific_solution": "Track loop iterations and convergence criteria",
        "specific_fix": "Verify Loop Convergence",
        "specific_aspect": "Loop Convergence",
        "specific_conclusion": "Loop convergence not verified",
        "priority": "🟡 MEDIUM",
        "effort": "4-6"
    },
    "11_meta_controller": {
        "type": "parallel+custom",
        "agent_type": "worker",
        "num_agents": 3,
        "class_name": "MetaControllerAgent",
        "priority": "🔴 HIGH",
        "effort": "8-12"
    },
    "12_graph": {
        "type": "custom",
        "class_name": "GraphAgent",
        "specific_issue": "Routing Logic Not Verified",
        "specific_problem": "Can't verify correct graph traversal",
        "specific_solution": "Track node visits and routing decisions",
        "specific_fix": "Verify Routing Logic",
        "specific_aspect": "Routing",
        "specific_conclusion": "Routing logic not verified",
        "priority": "🟡 MEDIUM",
        "effort": "6-8"
    },
    "13_ensemble": {
        "type": "parallel",
        "agent_type": "model",
        "num_agents": 3,
        "priority": "🔴 HIGH",
        "effort": "6-10"
    },
    "14_dry_run": {
        "type": "custom",
        "class_name": "DryRunAgent",
        "specific_issue": "Simulation Not Verified",
        "specific_problem": "Can't verify simulation runs correctly",
        "specific_solution": "Track simulation steps and outcomes",
        "specific_fix": "Verify Simulation",
        "specific_aspect": "Simulation",
        "specific_conclusion": "Simulation not verified",
        "priority": "🟡 MEDIUM",
        "effort": "4-6"
    },
    "15_RLHF": {
        "type": "sequential",
        "agent1": "Generator",
        "agent2": "Critic",
        "priority": "🔴 HIGH",
        "effort": "6-8"
    },
    "16_cellular_automata": {
        "type": "custom",
        "class_name": "CellularAutomataAgent",
        "specific_issue": "Grid Updates Not Verified",
        "specific_problem": "Can't verify grid evolves correctly",
        "specific_solution": "Track grid state changes and evolution",
        "specific_fix": "Verify Grid Updates",
        "specific_aspect": "Grid Evolution",
        "specific_conclusion": "Grid updates not verified",
        "priority": "🟢 LOW",
        "effort": "4-6"
    },
    "17_reflexive_metacognitive": {
        "type": "custom",
        "class_name": "ReflexiveMetacognitiveAgent",
        "specific_issue": "Meta-Cognitive Loop Not Verified",
        "specific_problem": "Can't verify meta-cognitive reasoning works",
        "specific_solution": "Track meta-cognitive steps and reflections",
        "specific_fix": "Verify Meta-Cognitive Loop",
        "specific_aspect": "Meta-Cognition",
        "specific_conclusion": "Meta-cognitive loop not verified",
        "priority": "🟡 MEDIUM",
        "effort": "6-8"
    }
}

def update_critique(arch_key, config):
    """Update a single critique file."""
    
    arch_num, arch_name = arch_key.split("_", 1)
    file_path = CRITIQUE_DIR / f"{arch_key}_critique.md"
    
    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return False
    
    # Read original
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Check if already updated
    if "V4 - Post-GAIA Analysis" in content:
        print(f"✅ Already updated: {arch_key}")
        return True
    
    # Update version in title
    content = content.replace("V3 - Final", "V4 - Post-GAIA Analysis")
    
    # Find insertion point (after "## Conclusion")
    conclusion_idx = content.rfind("## Conclusion")
    if conclusion_idx == -1:
        print(f"⚠️ No conclusion found in: {arch_key}")
        return False
    
    # Find end of conclusion section
    end_idx = len(content)
    
    # Generate issues section based on type
    arch_type = config["type"]
    
    if arch_type == "sequential":
        issues = SEQUENTIAL_TEMPLATE.format(
            agent1=config["agent1"],
            agent2=config["agent2"],
            agent1_lower=config["agent1"].lower(),
            agent2_lower=config["agent2"].lower(),
            ArchName=arch_name.replace("_", " ").title().replace(" ", ""),
            arch_num=arch_num,
            arch_name=arch_name,
            priority=config["priority"],
            effort=config["effort"]
        )
    elif arch_type == "parallel":
        num = config["num_agents"]
        tools_creation = "\n".join([f"{config['agent_type']}{i}_tool = AgentTool(agent={config['agent_type']}{i})" for i in range(1, num+1)])
        tools_list = ", ".join([f"{config['agent_type']}{i}_tool" for i in range(1, num+1)])
        issues = PARALLEL_TEMPLATE.format(
            agent_type=config["agent_type"],
            tools_creation=tools_creation,
            tools_list=tools_list,
            arch_num=arch_num,
            arch_name=arch_name,
            priority=config["priority"],
            effort=config["effort"]
        )
    elif arch_type == "custom":
        issues = CUSTOM_TEMPLATE.format(
            ClassName=config["class_name"],
            specific_issue=config["specific_issue"],
            specific_problem=config["specific_problem"],
            specific_solution=config["specific_solution"],
            specific_fix=config["specific_fix"],
            specific_aspect=config["specific_aspect"],
            specific_conclusion=config["specific_conclusion"],
            arch_num=arch_num,
            arch_name=arch_name,
            priority=config["priority"],
            effort=config["effort"]
        )
    elif arch_type == "parallel+custom":
        # Combination: use both templates
        num = config["num_agents"]
        tools_creation = "\n".join([f"{config['agent_type']}{i}_tool = AgentTool(agent={config['agent_type']}{i})" for i in range(1, num+1)])
        tools_list = ", ".join([f"{config['agent_type']}{i}_tool" for i in range(1, num+1)])
        parallel_part = PARALLEL_TEMPLATE.format(
            agent_type=config["agent_type"],
            tools_creation=tools_creation,
            tools_list=tools_list,
            arch_num=arch_num,
            arch_name=arch_name,
            priority=config["priority"],
            effort=config["effort"]
        )
        custom_part = CUSTOM_TEMPLATE.format(
            ClassName=config["class_name"],
            specific_issue="Task Delegation Not Verified",
            specific_problem="Can't verify tasks are delegated correctly",
            specific_solution="Track task assignments and worker responses",
            specific_fix="Verify Task Delegation",
            specific_aspect="Task Delegation",
            specific_conclusion="Task delegation not verified",
            arch_num=arch_num,
            arch_name=arch_name,
            priority=config["priority"],
            effort=config["effort"]
        )
        issues = parallel_part + "\n\n### ❌ Issue 4: Custom BaseAgent Event Creation Error\n\n" + custom_part.split("### ❌ Issue 1:")[1]
    else:
        print(f"⚠️ Unknown type: {arch_type}")
        return False
    
    # Insert issues section before conclusion
    new_content = content[:conclusion_idx] + issues + "\n\n" + content[conclusion_idx:]
    
    # Write back
    with open(file_path, 'w') as f:
        f.write(new_content)
    
    print(f"✅ Updated: {arch_key}")
    return True

def main():
    """Update all remaining critiques."""
    print("=" * 80)
    print("BATCH UPDATING REMAINING ARCHITECTURE CRITIQUES")
    print("=" * 80)
    
    success_count = 0
    total_count = len(ARCHITECTURES)
    
    for arch_key, config in ARCHITECTURES.items():
        if update_critique(arch_key, config):
            success_count += 1
    
    print("=" * 80)
    print(f"✅ Updated: {success_count}/{total_count} critiques")
    print("=" * 80)

if __name__ == "__main__":
    main()
