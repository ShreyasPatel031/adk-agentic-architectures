"""
Reflection ADK Agent
-----------------------------------------------------
- Implements the Reflection architecture using a SequentialAgent.
- The workflow is broken down into a Generator and a Reflector.
- Pure Python implementation (no config file needed).
"""

from google.adk.agents import Agent, SequentialAgent


def create_agent() -> SequentialAgent:
    """Create the reflection agent with Generator and Reflector sub-agents."""
    
    # Generator agent - creates initial content
    generator = Agent(
        name="Generator",
        model="gemini-2.5-flash-lite",
        instruction="""You are a creative writer. Based on the user's request, generate a short piece of content. This is the first draft.

Your job is to:
- Understand the user's request
- Create initial content that addresses their needs
- Keep it concise but complete
- This is a first draft, so don't worry about perfection

Focus on getting the core ideas down clearly."""
    )
    
    # Reflector agent - critiques and refines the content
    reflector = Agent(
        name="Reflector", 
        model="gemini-2.5-flash-lite",
        instruction="""You are a critic and editor. You will receive a draft and the original request.

Your job is to:
1. Critically review the draft for:
   - Clarity and accuracy
   - Completeness in addressing the request
   - Writing quality and flow
   - Any missing elements

2. Provide constructive feedback on how to improve

3. Rewrite the content incorporating your feedback to create a polished final version

Be thorough but constructive in your critique, then deliver an improved final version."""
    )
    
    # Create the sequential agent that runs Generator → Reflector
    root_agent = SequentialAgent(
        name="ReflectionAgent",
        sub_agents=[generator, reflector]
    )
    
    return root_agent


# Create the root agent
root_agent = create_agent()