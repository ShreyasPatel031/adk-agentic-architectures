# Agent Configurations

This directory contains individual configuration directories for each agent architecture.

## Structure

```
configs/
├── reflection/           # Reflection agent configuration
│   └── agent.yaml       # Agent config file
├── react/               # ReAct agent configuration  
│   └── agent.yaml       # Agent config file
├── tool_use/            # Tool Use agent configuration
│   └── agent.yaml       # Agent config file
└── README.md            # This file
```

## Adding New Agents

To add a new agent architecture:

1. Create a new directory: `configs/your_agent_name/`
2. Add `agent.yaml` configuration file
3. Follow the existing pattern for `agent_class` and `create_agent_func`
4. Test with: `python gaia/run_agent.py --agent your_agent_name --dry_run`

## Configuration Format

Each `agent.yaml` should contain:

```yaml
agent_class: agents.adk_agent_adapter.AdkAgentAdapter
create_agent_func: adk_agentic_architectures.XX_your_arch.your_agent.build_agent_from_config
architecture: your_arch_name
model: gemini-2.5-flash-lite
prompt: "Answer the following question:"
agent_config:
  # Agent-specific configuration copied from adk-agentic-architectures/
```

