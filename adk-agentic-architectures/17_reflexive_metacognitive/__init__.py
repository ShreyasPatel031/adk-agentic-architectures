from types import SimpleNamespace
from .reflexive_metacognitive_agent import create_reflexive_metacognitive_agent, load_config

default_config = load_config()
root_agent = create_reflexive_metacognitive_agent(default_config)
agent = SimpleNamespace(root_agent=root_agent)
