"""
RLHF ADK Agent - Human feedback
"""

import yaml
from pathlib import Path
from google.adk.agents import Agent, BaseAgent, SequentialAgent, LoopAgent
from types import SimpleNamespace

# Import from core
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from core import create_tracer, create_tool_wrappers

import logging
logger = logging.getLogger('rlhf')


def load_config(config_path: str = None) -> dict:
    """Load configuration from YAML"""
    if config_path is None:
        config_path = Path(__file__).parent / "config" / "rlhf_agent.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def create_rlhf_agent(config: dict) -> Agent:
    """Create agent from configuration"""
    
    # Setup tracing
    tracer = create_tracer(config['output']['trace_directory'])
    callbacks = tracer.get_callbacks()
    
    # Setup tools
    wrapped_tools = []
    if config.get('tools'):
        wrapped_tools = create_tool_wrappers(
            tools=config['tools'],
            model=config['model'],
            callbacks=callbacks
        )
    
    # Create agents from config
    draft = Agent(
        name=config['agents']['draft']['name'],
        instruction=config['agents']['draft']['instruction'],
        model=config['model'],
        tools=wrapped_tools,
        output_key=config['agents']['draft']['output_key'],
        **callbacks
    )
    
    critic = Agent(
        name=config['agents']['critic']['name'],
        instruction=config['agents']['critic']['instruction'],
        model=config['model'],
        output_key=config['agents']['critic']['output_key'],
        **callbacks
    )
    
    reviser = Agent(
        name=config['agents']['reviser']['name'],
        instruction=config['agents']['reviser']['instruction'],
        model=config['model'],
        output_key=config['agents']['reviser']['output_key'],
        **callbacks
    )
    
    # Wire architecture
    refinement_loop = LoopAgent(
        name="RefinementLoop",
        sub_agents=[
            SequentialAgent(
                name="CriticReviseSequence",
                sub_agents=[critic, reviser],
                **callbacks
            )
        ],
        max_iterations=3,
        **callbacks
    )
    
    root = SequentialAgent(
        name="RLHFAgent",
        sub_agents=[draft, refinement_loop],
        **callbacks
    )
    
    return root

# Exports for __init__.py
def create_agent(config: dict) -> BaseAgent:
    return create_rlhf_agent(config)

default_config = load_config()
root_agent = create_agent(default_config)
agent = SimpleNamespace(root_agent=root_agent)
