from types import SimpleNamespace
from .rlhf_agent import create_rlhf_agent, load_config

default_config = load_config()
root_agent = create_rlhf_agent(default_config)
agent = SimpleNamespace(root_agent=root_agent)
