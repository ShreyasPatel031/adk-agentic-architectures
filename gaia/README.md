# GAIA Benchmarking Framework for ADK Agent Architectures

This framework enables benchmarking of different agent architectures from the `adk-agentic-architectures` directory against the GAIA (General AI Assistant) dataset without modifying the original agent code.

## Overview

The GAIA dataset tests agents on complex, multi-step reasoning tasks that require tool use, web search, and code execution. This framework provides:

1. **Clean Directory Structure**: Each agent has its own directory with independent configs and results
2. **Universal Agent Adapter**: Single adapter that works with all ADK agent types
3. **Centralized Running**: One command to run any agent with automatic evaluation
4. **Organized Results**: Separate results directory per agent with structured output

## Directory Structure

```
gaia/
├── README.md                    # Main documentation
├── PORTING_GUIDE.md            # How to port any ADK agent  
├── PERFORMANCE_ANALYSIS.md     # Detailed performance analysis
├── run_agent.py                # Universal agent runner
├── download_full_gaia.py       # Download GAIA dataset
├── core/                        # Core framework files
│   ├── runner.py               # Legacy runner (preserved)
│   ├── eval_local.py           # Evaluation utilities
│   ├── loader.py               # Dataset loading utilities
│   └── normalize.py            # Official GAIA scorer
├── agents/                      # Universal agent adapter
│   └── adk_agent_adapter.py    # Works with ALL ADK agents
├── configs/                     # Individual agent configurations
│   ├── reflection/             
│   │   └── agent.yaml          # Reflection agent config
│   ├── react/                  
│   │   └── agent.yaml          # ReAct agent config
│   └── tool_use/              
│       └── agent.yaml          # Tool use agent config
├── results/                     # Agent results (one per agent)
│   ├── reflection/             
│   │   └── reflection_results.jsonl
│   ├── react/                
│   │   └── react_results.jsonl
│   └── tool_use/             
│       └── tool_use_results.jsonl
└── datasets/                    # GAIA datasets
    ├── dev/                    # Small test set (5 questions)
    │   ├── metadata.jsonl     
    │   └── answers.jsonl      
    └── full/dev/               # Full GAIA validation (165 questions)
        ├── metadata.jsonl      # Real GAIA questions
        ├── answers.jsonl       # Ground truth
        └── *.xlsx, *.pdf, *.mp3 # Supplementary files
```

## Quick Start

### 1. Setup Environment

```bash
# Ensure you have GOOGLE_API_KEY in your .env file
echo "GOOGLE_API_KEY=your_api_key_here" > .env

# Install dependencies (if not already installed)
pip install python-dotenv tqdm pyyaml
```

### ⚠️ Important: GAIA Dataset Access

**By default, this framework uses only 5 test questions for verification.**

**For the full GAIA dataset (450+ questions):**

1. **Request Access**: Visit [GAIA Dataset on Hugging Face](https://huggingface.co/datasets/gaia-benchmark/GAIA) and request access (it's gated to prevent contamination)

2. **Download Full Dataset**: 
```bash
# After getting HF access token:
python gaia/download_gaia_dataset.py --auth_token YOUR_HF_TOKEN --output_dir gaia/datasets/full
```

3. **Run with Full Dataset**:
```bash
python gaia/run_agent.py --agent reflection --full --gaia_dir gaia/datasets/full/dev --workers 10
```

### 2. Run Agent Tests

**Small Test Set (5 questions - for verification):**
```bash
# Test individual agents with dry run (5 tasks)
python gaia/run_agent.py --agent reflection --dry_run
python gaia/run_agent.py --agent react --dry_run
python gaia/run_agent.py --agent tool_use --dry_run

# Full evaluation on test set
python gaia/run_agent.py --agent reflection --full --workers 5

# Evaluate existing results
python gaia/run_agent.py --agent reflection --eval
```

**Full GAIA Dataset (450+ questions - after downloading):**
```bash
# Run on full dataset (requires download first)
python gaia/run_agent.py --agent reflection --full --gaia_dir gaia/datasets/full/dev --workers 20
python gaia/run_agent.py --agent react --full --gaia_dir gaia/datasets/full/dev --workers 20
```

## Architecture Integration

### Currently Working Agents

✅ **Reflection Agent** (`configs/reflection/`) - ADK SequentialAgent with Generator→Reflector pattern  
✅ **ReAct Agent** (`configs/react/`) - Reasoning and Acting with tools in a loop  
✅ **Tool Use Agent** (`configs/tool_use/`) - Sequential workflow with nested tool loops

### Adding ANY Agent from `adk-agentic-architectures/`

**📖 See the complete [PORTING_GUIDE.md](PORTING_GUIDE.md) for detailed instructions!**

Quick example for any agent:

```bash
# 1. Analyze the agent structure
ls adk-agentic-architectures/04_planning/
cat adk-agentic_architectures/04_planning/config/planning_agent.yaml

# 2. Create directories  
mkdir gaia/configs/planning && mkdir gaia/results/planning

# 3. Create agent.yaml (copy their config + add adapter info)
# 4. Test with dry run
python gaia/run_agent.py --agent planning --dry_run

# 5. Run full evaluation
python gaia/run_agent.py --agent planning --full --gaia_dir gaia/datasets/full/dev --workers 10
```

**All Available Agents to Port:**
- `01_reflection/` ✅ | `02_tool_use/` ✅ | `03_ReAct/` ✅  
- `04_planning/` 📋 | `05_multi_agent/` 📋 | `06_PEV/` 📋
- `07_blackboard/` 📋 | `08_episodic_with_semantic/` 📋 | `09_tree_of_thoughts/` 📋
- `10_mental_loop/` 📋 | `11_meta_controller/` 📋 | `12_graph/` 📋
- `13_ensemble/` 📋 | `14_dry_run/` 📋 | `15_RLHF/` 📋  
- `16_cellular_automata/` 📋 | `17_reflexive_metacognitive/` 📋

**Legend:** ✅ Working | 📋 Ready to port (see PORTING_GUIDE.md)

## File Structure

```
gaia/
├── README.md                    # This file
├── WORKING_AGENTS.md           # Status of tested agents
├── runner.py                   # Main benchmarking script
├── loader.py                   # GAIA dataset loading utilities
├── eval_local.py              # Local evaluation script
├── normalize.py               # Answer normalization for evaluation
├── download_gaia.py           # Dataset download utility
├── prepare_data.py            # Dataset preparation utility
├── agents/
│   ├── single_agent.py        # Simple single-turn agent
│   └── adk_agent_adapter.py   # Universal ADK agent adapter
├── dev/                       # GAIA dataset (metadata.jsonl, answers.jsonl)
├── *.yaml                     # Agent configuration files
└── *.jsonl                    # Results from evaluations
```

## Architecture-Specific Notes

### Simple Agents (Functions)

For agents with simple creation functions like `create_reflection_agent(config)`:

```yaml
create_agent_func: adk_agentic_architectures.01_reflection.reflection_agent.create_reflection_agent
# No agent_config needed - uses top-level config directly
```

### Complex Agents (Config-driven)

For agents using `build_agent_from_config(workflow_config)`:

```yaml
create_agent_func: adk_agentic_architectures.03_ReAct.react_agent.build_agent_from_config
agent_config:
  # Structured config matching the agent's expected format
```

## Performance Analysis

### Current Performance (Full GAIA Dataset - 165 questions):

- **Reflection Agent**: **1.21% accuracy** (2/165 correct)
- **ReAct Agent**: **0.00% accuracy** (0/165 correct)
- **Tool Use Agent**: Ready for evaluation

### Why Low Performance?

**📖 See detailed analysis in [PERFORMANCE_ANALYSIS.md](PERFORMANCE_ANALYSIS.md)**

**Quick Summary**: 
- Agents provide verbose explanations instead of precise answers
- GAIA expects exact answers: "42" or "egalitarian" 
- Agents return: explanations, tool calls, JSON responses
- Missing file processing capabilities for GAIA's 21 supplementary files

**Expected Improvement**: 15-30% accuracy with GAIA-specific optimizations
- **Expected Performance**: GAIA is extremely challenging and requires sophisticated reasoning, tool use, and multi-step problem solving

### To Get Real Performance Numbers:

1. **Download Full Dataset**: Use `gaia/download_gaia_dataset.py` with HF access token
2. **Run Full Evaluation**: `python gaia/run_agent.py --agent reflection --full --gaia_dir path/to/full/dataset --workers 20`
3. **Compare Architectures**: Run multiple agents on same full dataset for fair comparison

## Troubleshooting

### Common Issues

1. **ModuleNotFoundError**: Ensure project root is in Python path
2. **Config parsing errors**: Check YAML syntax and dataclass field names
3. **API timeouts**: Reduce `num_workers` or increase timeout settings

### Manual Testing

Test individual agents directly:

```python
from gaia.agents.adk_agent_adapter import AdkAgentAdapter
import yaml

with open('gaia/react.yaml') as f:
    config = yaml.safe_load(f)

agent = AdkAgentAdapter(config)
result = agent.process_message("What is 2+2?")
print(result)
```

---

This framework provides a clean separation between the original ADK agent implementations and the GAIA benchmarking infrastructure, allowing for easy testing and comparison of different architectural approaches.
