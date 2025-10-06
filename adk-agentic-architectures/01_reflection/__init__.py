"""
Exposes the create_reflection_agent function for the ADK Reflection agent.
"""

from types import SimpleNamespace
from .reflection_agent import create_reflection_agent

agent = SimpleNamespace(create_reflection_agent=create_reflection_agent)
