# Results Directory

This directory contains individual result directories for each agent architecture.

## Structure

```
results/
├── reflection/          # Reflection agent results
│   └── reflection_results.jsonl
├── react/              # ReAct agent results  
│   └── react_results.jsonl
├── tool_use/           # Tool Use agent results
│   └── tool_use_results.jsonl
└── README.md           # This file
```

## Result Files

Each agent directory contains:
- `{agent}_results.jsonl`: Structured JSONL results from agent evaluation
- Each line contains: `{"id": "1", "prediction": "...", "level": 1, "category": "...", "wall_time_ms": 1234, "architecture": "agent_name", "config_file": "..."}`

## Running Evaluations

```bash
# Run agent and evaluate
python gaia/run_agent.py --agent reflection --dry_run

# Evaluate existing results only
python gaia/run_agent.py --agent reflection --eval
```

Results are automatically saved and evaluated when running agents.

