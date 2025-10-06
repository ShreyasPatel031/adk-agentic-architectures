# GAIA Agent Porting Guide

This guide explains how to port any agent architecture from `adk-agentic-architectures/` to work with the GAIA benchmarking framework.

## Overview

The GAIA framework provides a clean, standardized way to evaluate ADK agent architectures against the challenging GAIA dataset (165+ questions with supplementary files). This guide shows you exactly how to add any agent from the `adk-agentic-architectures/` directory.

## Quick Start

```bash
# 1. Add your agent configuration
mkdir gaia/configs/your_agent
cp your_template_config.yaml gaia/configs/your_agent/agent.yaml

# 2. Create results directory  
mkdir -p gaia/results/your_agent

# 3. Test with dry run
python gaia/run_agent.py --agent your_agent --dry_run

# 4. Run full evaluation
python gaia/run_agent.py --agent your_agent --full --gaia_dir gaia/datasets/full/dev --workers 10
```

## Folder Hierarchy

The GAIA framework uses this clean, organized structure:

```
gaia/
├── README.md                    # Main documentation
├── PORTING_GUIDE.md            # This file
├── WORKING_AGENTS.md           # Status of tested agents
├── run_agent.py                # Main runner for all agents
├── download_full_gaia.py       # Download GAIA dataset
├── core/                        # Core framework files
│   ├── runner.py               # Legacy runner (preserved)
│   ├── eval_local.py           # Evaluation utilities
│   ├── loader.py               # Dataset loading
│   └── normalize.py            # Official GAIA scoring
├── agents/                      # Universal agent adapter
│   └── adk_agent_adapter.py    # Works with ALL ADK agents
├── configs/                     # Individual agent configs
│   ├── reflection/
│   │   └── agent.yaml          # Reflection agent config
│   ├── react/
│   │   └── agent.yaml          # ReAct agent config  
│   ├── tool_use/
│   │   └── agent.yaml          # Tool use agent config
│   └── your_agent/             # ← ADD YOUR AGENT HERE
│       └── agent.yaml          # ← YOUR CONFIG HERE
├── results/                     # Agent results (one per agent)
│   ├── reflection/
│   │   └── reflection_results.jsonl
│   ├── react/
│   │   └── react_results.jsonl
│   ├── tool_use/
│   │   └── tool_use_results.jsonl
│   └── your_agent/              # ← YOUR RESULTS HERE
│       └── your_agent_results.jsonl
└── datasets/                    # GAIA datasets
    ├── dev/                     # Small test set (5 questions)
    └── full/dev/                # Full GAIA validation set (165 questions)
        ├── metadata.jsonl      # Questions
        ├── answers.jsonl       # Ground truth
        └── *.xlsx, *.pdf, ...  # Supplementary files
```

## Step-by-Step Porting Process

### Step 1: Understand Your Agent

First, identify your agent's structure from `adk-agentic-architectures/`:

```bash
# Example: Looking at planning agent
ls adk-agentic-architectures/04_planning/
# → planning_agent.py  config/  README.md

# Check the agent creation function
grep "def" adk-agentic-architectures/04_planning/planning_agent.py
# → Look for: create_agent_from_config, build_agent, etc.

# Check config format
cat adk-agentic-architectures/04_planning/config/planning_agent.yaml
```

**Two Common Patterns:**

1. **Simple Functions**: `create_reflection_agent(config)` 
2. **Structured Config**: `build_agent_from_config(workflow_config)`

### Step 1.5: Apply Tool Instantiation Best Practices

**🚨 CRITICAL**: Before porting, ensure your agent follows these patterns:

```python
# ✅ CORRECT: Tool instantiation
def resolve_tools(tool_names):
    resolved_tools = []
    for tool_name in tool_names:
        if tool_name == "google_search":
            from google.adk.tools.google_search_tool import GoogleSearchTool
            gs = GoogleSearchTool()  # ← Instance, not module
            resolved_tools.append(gs)
    
    # Validate all tools are callable
    for t in resolved_tools:
        assert hasattr(t, "name") and callable(getattr(t, "run_async", None))
    
    return resolved_tools

# ✅ CORRECT: State injection for SequentialAgent
generator = Agent(
    name="Generator",
    output_key="generator_response"  # ← Writes to session.state
)

reflector = Agent(
    name="Reflector", 
    instruction="Extract answer from: {generator_response}"  # ← State injection
)
```

### Step 2: Create Your Agent Configuration

Create the configuration directory and file:

```bash
mkdir gaia/configs/planning
mkdir -p gaia/results/planning
```

**Pattern 1: Simple Function** (like Reflection):

```yaml
# gaia/configs/planning/agent.yaml
agent_class: agents.adk_agent_adapter.AdkAgentAdapter
create_agent_func: adk_agentic_architectures.04_planning.planning_agent.create_planning_agent
architecture: planning
model: gemini-2.5-flash-lite
prompt: "Answer the following question:"
# Any additional config needed by your agent
```

**Pattern 2: Structured Config** (like ReAct, Tool Use):

```yaml
# gaia/configs/planning/agent.yaml  
agent_class: agents.adk_agent_adapter.AdkAgentAdapter
create_agent_func: adk_agentic_architectures.04_VLANning.planning_agent.build_agent_from_config
architecture: planning
model: gemini-2.5-flash-lite
prompt: "Answer the following question:"
agent_config:
  # Copy the YAML content from adk-agentic-architectures/04_planning/config/
  name: PlanningAgent
  architecture: sequential  # or loop, parallel, custom
  sub_agents:
    - name: Planner
      model: gemini-2.5-flash-lite
      instruction: "You are a planner..."
      output_key: "plan"
    - name: Executor  
      model: gemini-2.5-flash-lite
      tools: [google_search, code_executor]
      instruction: "Execute the plan: {plan}"
      output_key: "result"
```

### Step 3: Test Your Agent

```bash
# Dry run test (5 questions)
python gaia/run_agent.py --agent planning --dry_run

# If successful, run full evaluation
python gaia/run_agent.py --agent planning --full --gaia_dir gaia/datasets/full/dev --workers 10
```

### Step 4: Verify Results

```bash
# Check results
cat gaia/results/planning/planning_results.jsonl | head -3

# Evaluate performance
python gaia/run_agent.py --agent planning --eval
```

## Available Agent Architectures

Here are all the architectures you can port from `adk-agentic-architectures/`:

| Agent | Directory | Complexity | Notes |
|-------|-----------|------------|-------|
| Reflection | `01_reflection/` | Simple | ✅ Working |
| Tool Use | `02_tool_use/` | Structured | ✅ Ready |
| ReAct | `03_ReAct/` | Structured | ✅ Working |
| Planning | `04_planning/` | Structured | ⭐ Good candidate |
| Multi-agent | `05_multi_agent/` | Complex | ⭐ Interesting |
| PEV | `06_PEV/` | Structured | ⭐ PEV = Plan, Execute, Verify |
| Blackboard | `07_blackboard/` | Complex | ⭐ Collaborative |
| Episodic | `08_episodic_with_semantic/` | Abstract | 🔶 Advanced |
| Tree of Thoughts | `09_tree_of_thoughts/` | Structured | 🔶 Interesting |
| Mental Loop | `10_mental_loop/` | Recursive | 🔶 Complex |
| Meta Controller | `11_meta_controller/` | Hierarchical | 🔶 Advanced |
| Graph | `12_graph/` | Graph-based | ⭐ Unique |
| Ensemble | `13_ensemble/` | Multiple agents | ⭐ Meta-level |
| Dry Run | `14_dry_run/` | Testing | 🔶 Testing purposes |
| RLHF | `15_RLHF/` | Reinforcement | 🔶 Specialized |
| Cellular Automata | `16_cellular_automata/` | Novel | 🔶 Experimental |
| Reflexive | `17_reflexive_metacognitive/` | Self-reflecting | 🔶 Advanced |

**Legend:** ✅ Ready to port | ⭐ Good candidates | 🔶 Advanced/experimental

## Common Patterns & Solutions

### Pattern 1: Simple Function Agents

```yaml
# Example: Reflection agent
agent_class: agents.adk_agent_adapter.AdkAgentAdapter
create_agent_func: adk_agentic_architectures.01_reflection.reflection_agent.create_reflection_agent
architecture: reflection
model: gemini-2.5-flash-lite
prompt: "Answer the following question:"
```

### Pattern 2: Workflow-Based Agents

```yaml
# Example: ReAct agent
agent_class:agents.adk_agent_adapter.AdkAgentAdapter
create_agent_func: adk_agentic_architectures.03_ReAct.react_agent.build_agent_from_config
architecture: react
model: gemini-2.5-flash-lite
prompt: "Answer the following question:"
agent_config:
  name: ReActAgent
  architecture: loop
  max_iterations: 5
  sub_agents:
    - name: Reasoner
      model: gemini-2.5-flash-lite
      instruction: "Analyze the request..."
      output_key: "reasoning"
    - name: Actor
      model: gemini-2.5-flash-lite
      tools: [google_search, code_executor]
      instruction: "Execute: {reasoning}"
      output_key: "action_result"
```

### Pattern 3: Tools with Custom Instructions

```yaml
agent_config:
  sub_agents:
    - name: Researcher
      model: gemini-2.5-flash-lite
      tools: [google_search, web_scraper]
      instruction: "Research the topic thoroughly using available tools"
      output_key: "research"
    - name: Analyzer
      model: gemini-2.5-flash-lite  
      instruction: "Analyze the research: {research}"
      output_key: "analysis"
```

## Troubleshooting

### 🚨 Critical: Tool Instantiation Issues

#### Issue: Tools not being called despite being configured
```
Logs show: "🔧 google_search.run_async called" but no actual execution
```
**Root Cause**: Tool module imported instead of tool instance
**Fix**: 
```python
# WRONG: Module import
from google.adk.tools import google_search
tools.append(google_search)  # Module has no .run_async

# CORRECT: Tool instance
from google.adk.tools.google_search_tool import GoogleSearchTool
tools.append(GoogleSearchTool())  # Instance has .run_async
```

#### Issue: `ValidationError: Extra inputs are not permitted`
```
tool_calling, tool_mode
```
**Root Cause**: ADK doesn't support these parameters
**Fix**: Remove `tool_calling=True` and `tool_mode="function"` - just use proper tool instances

#### Issue: Empty generator outputs
```
generator_output: ""
reflector_output: "Made up answer"
```
**Root Cause**: Tools not properly instantiated or state injection broken
**Fix**: 
1. Validate tool instantiation with `assert hasattr(t, "run_async")`
2. Ensure `output_key="generator_response"` on generator
3. Use `{generator_response}` template in reflector instruction

### 🔄 State Injection Issues

#### Issue: Reflector not receiving generator output
```
generator_response: ""  # Empty in logs
```
**Root Cause**: Missing `output_key` or broken state injection
**Fix**:
```python
# Generator must write to state
generator = Agent(output_key="generator_response")

# Reflector must read from state  
reflector = Agent(instruction="Based on: {generator_response}")
```

#### Issue: `AttributeError: 'InvocationContext' object has no attribute 'state'`
**Root Cause**: Incorrect state access
**Fix**: Use `ctx.session.state` not `ctx.state`

### 📊 Performance Issues

#### Issue: Low Performance (0-3% accuracy)

**📖 See [PERFORMANCE_ANALYSIS.md](PERFORMANCE_ANALYSIS.md) for detailed explanation**

**Quick Fix**: Low performance is expected for agents not optimized for GAIA. Common issues:
- Agents provide verbose explanations instead of precise answers
- Missing file processing for supplementary files (Excel, PDF, audio)  
- Tool calls return JSON instead of final answers
- Prompting optimized for conversation, not precise extraction

#### Issue: Agent gives up on file/image tasks
```
"I cannot access local files" or "I cannot process images"
```
**Root Cause**: Agent not instructed to search for content
**Fix**: Update instructions to search for file content online:
```
When files are mentioned → Search for "[filename] content" or "[topic] file"
When images are mentioned → Search for "[description] image" or "[topic] visual"
NEVER say "cannot access" - ALWAYS search first
```

### 🔧 Configuration Issues

#### Issue: `ModuleNotFoundError: No module named '01_reflection'`

**Solution**: The `AdkAgentAdapter` handles numbered directories automatically using file-based imports.

#### Issue: `TypeError: 'SubAgentConfig' object has no attribute 'sub_agents'`

**Solution**: The adapter dynamically loads dataclass configurations from your agent module. Make sure your `agent_config` YAML matches the expected structure.

#### Issue: Empty responses

**Solution**: Some agents return structured JSON instead of final answers. This is expected behavior - the evaluation handles extraction.

#### Issue: `ValueError: ❌ MISSING generator_instruction in config`

**Root Cause**: Agent using fallback instructions instead of explicit config
**Fix**: Remove all fallback logic, require explicit instructions:
```python
def get_instructions(config):
    if "generator_instruction" not in config:
        raise ValueError("❌ MISSING generator_instruction in config - NO FALLBACKS ALLOWED")
    return config["generator_instruction"]
```

### 🎯 GAIA-Specific Issues

#### Issue: Low accuracy on GAIA

**GAIA is extremely challenging!** Even state-of-the-art agents achieve single-digit accuracy. Focus on:
- Answer extraction (agents give explanations instead of precise answers)
- Tool usage capabilities
- Multi-step reasoning

#### Issue: Dry run shows different results than full run
**Root Cause**: Different instructions being used
**Fix**: Ensure both use same config file, remove all fallback logic

#### Issue: Evaluation shows 0% accuracy
**Root Cause**: Missing ground truth answers in dataset
**Fix**: Use `gaia/datasets/full/dev` which has proper `answers.jsonl`

## Example: Planning Agent Port

```bash
# 1. Analyze the planning agent
ls adk-agentic-architectures/04_planning/
cat adk-agentic-architectures/04_planning/config/planning_agent.yaml

# 2. Create config
mkdir gaia/configs/planning
mkdir -p gaia/results/planning

# 3. Create agent.yaml (copy from their config)
cp adk-agentic_architectures/04_planning/config/planning_agent.yaml gaia/configs/planning/agent.yaml

# 4. Add adapter information
cat >> gaia/configs/planning/agent.yaml << 'EOF'
agent_class: agents.adk_agent_adapter.AdkAgentAdapter
create_agent_func: adk_agentic_architectures.04_planning.planning_agent.build_agent_from_config
architecture: planning
model: gemini-2.5-flash-lite
prompt: "Answer the following question:"
EOF

# 5. Test
python gaia/run_agent.py --agent planning --dry_run
```

## Next Steps

1. **Port your chosen agent** using the patterns above
2. **Run evaluations** on the full GAIA dataset  
3. **Compare performance** across architectures
4. **Analyze results** to understand strengths/weaknesses
5. **Improve agents** based on GAIA insights

The framework handles the complexity - you just need to add your configuration!

---

For questions or issues, check the `WORKING_AGENTS.md` file or run agents with `--dry_run` for debugging.
