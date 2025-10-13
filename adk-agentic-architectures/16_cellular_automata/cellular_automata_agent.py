"""
Cellular Automata ADK Agent - Grid-based problem solving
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
logger = logging.getLogger('cellular_automata')


def load_config(config_path: str = None) -> dict:
    """Load configuration from YAML"""
    if config_path is None:
        config_path = Path(__file__).parent / "config" / "cellular_automata_agent.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def create_cellular_automata_agent(config: dict) -> Agent:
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
    cell = Agent(
        name=config['agents']['cell']['name'],
        instruction=config['agents']['cell']['instruction'],
        model=config['model'],
        tools=wrapped_tools,
        **callbacks
    )
    
    grid = Agent(
        name=config['agents']['grid']['name'],
        instruction=config['agents']['grid']['instruction'],
        model=config['model'],
        tools=[cell],
        **callbacks
    )
    
    root = Agent(
        name=config['agents']['root']['name'],
        instruction=config['agents']['root']['instruction'],
        model=config['model'],
        tools=[grid],
        **callbacks
    )
    
    return root

# Exports for __init__.py
def create_agent(config: dict) -> BaseAgent:
    return create_cellular_automata_agent(config)

default_config = load_config()
root_agent = create_agent(default_config)
agent = SimpleNamespace(root_agent=root_agent)
