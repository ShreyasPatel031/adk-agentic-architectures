"""
Reflexive Metacognitive ADK Agent - Self-aware problem solving
"""

import yaml
from pathlib import Path
from google.adk.agents import Agent, BaseAgent
from types import SimpleNamespace

# Import from core
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from core import create_tracer, create_tool_wrappers

import logging
logger = logging.getLogger('reflexive_metacognitive')


def load_config(config_path: str = None) -> dict:
    """Load configuration from YAML"""
    if config_path is None:
        config_path = Path(__file__).parent / "config" / "reflexive_metacognitive_agent.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def create_reflexive_metacognitive_agent(config: dict) -> Agent:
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
    analyst = Agent(
        name=config['agents']['analyst']['name'],
        instruction=config['agents']['analyst']['instruction'],
        model=config['model'],
        tools=wrapped_tools,
        **callbacks
    )
    
    reasoner = Agent(
        name=config['agents']['reasoner']['name'],
        instruction=config['agents']['reasoner']['instruction'],
        model=config['model'],
        **callbacks
    )
    
    executor = Agent(
        name=config['agents']['executor']['name'],
        instruction=config['agents']['executor']['instruction'],
        model=config['model'],
        tools=wrapped_tools,
        **callbacks
    )
    
    root = Agent(
        name=config['agents']['root']['name'],
        instruction=config['agents']['root']['instruction'],
        model=config['model'],
        tools=[analyst, reasoner, executor],
        **callbacks
    )
    
    return root

# Exports for __init__.py
def create_agent(config: dict) -> BaseAgent:
    return create_reflexive_metacognitive_agent(config)

default_config = load_config()
root_agent = create_agent(default_config)
agent = SimpleNamespace(root_agent=root_agent)
