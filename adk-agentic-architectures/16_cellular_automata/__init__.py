from types import SimpleNamespace
from .cellular_automata_agent import create_cellular_automata_agent, load_config

default_config = load_config()
root_agent = create_cellular_automata_agent(default_config)
agent = SimpleNamespace(root_agent=root_agent)
