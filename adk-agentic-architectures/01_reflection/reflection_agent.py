"""
Reflection ADK Agent
-----------------------------------------------------
- Implements the Reflection architecture using a SequentialAgent.
- The workflow is broken down into a Generator and a Reflector.
- Supports configurable tools and prompt templates for different use cases.
- Includes detailed logging for debugging and analysis.
"""

import logging
import json
from typing import List, Dict, Any, Tuple
from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

# Set up detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('reflection_agent')




def resolve_tools(tools: List[str], gaia_dir: str = None) -> Tuple[List[Any], Any]:
    """Resolve tool names to actual tool instances."""
    resolved_tools = []
    code_executor = None

    if "google_search" in tools:
        try:
            # ✅ FIX 1: Import and instantiate the actual tool class
            from google.adk.tools.google_search_tool import GoogleSearchTool
            gs = GoogleSearchTool()  # instance has .name and .run_async
            resolved_tools.append(gs)
            
            # Add logging to track tool calls
            orig_run_async = gs.run_async
            async def logged_run_async(*args, **kwargs):
                logger.info("🔧 google_search.run_async called with %s", kwargs)
                res = await orig_run_async(*args, **kwargs)
                logger.info("🔧 google_search.run_async returned type=%s keys=%s",
                           type(res), list(res.keys()) if isinstance(res, dict) else None)
                return res
            gs.run_async = logged_run_async
            
            logger.info("✅ Attached tool instance: GoogleSearchTool (run_async=%s)", 
                       callable(getattr(gs, "run_async", None)))
        except Exception as e:
            logger.exception("Failed to import GoogleSearchTool: %s", e)

    # Add file processing tool if gaia_dir is provided
    if "file_processor" in tools and gaia_dir:
        try:
            from gaia.core.file_processing_tool import GAIAFileProcessingTool
            file_tool = GAIAFileProcessingTool(gaia_dir)
            resolved_tools.append(file_tool)
            logger.info("✅ Attached file processing tool for GAIA dataset: %s", gaia_dir)
        except Exception as e:
            logger.exception("Failed to import GAIAFileProcessingTool: %s", e)

    # Handle code_executor separately - it's configured on agent directly
    if "code_executor" in tools:
        try:
            from google.adk.code_executors import BuiltInCodeExecutor
            code_executor = BuiltInCodeExecutor()
            logger.info("✅ BuiltInCodeExecutor instantiated successfully")
        except Exception as e:
            logger.exception("Failed to init BuiltInCodeExecutor: %s", e)

    # ✅ FIX 2: Fail fast if a "tool" isn't callable
    for t in resolved_tools:
        assert hasattr(t, "name") and callable(getattr(t, "run_async", None)), \
            f"Invalid tool: {t!r} (needs .name and .run_async)"

    return resolved_tools, code_executor

def _is_valid_tool(t):
    """Check if an object looks like a valid tool."""
    return hasattr(t, "name") and callable(getattr(t, "run_async", None))

def get_default_instructions(config: Dict[str, Any]) -> Dict[str, str]:
    """Get instructions from config - NO FALLBACKS, BREAK IF MISSING."""
    
    # REQUIRED: Both instructions must be explicitly provided in config
    if "generator_instruction" not in config:
        raise ValueError("❌ MISSING generator_instruction in config - NO FALLBACKS ALLOWED")
    if "reflector_instruction" not in config:
        raise ValueError("❌ MISSING reflector_instruction in config - NO FALLBACKS ALLOWED")
    
    return {
        "generator": config["generator_instruction"],
        "reflector": config["reflector_instruction"]
    }

def create_reflection_agent(config: dict, gaia_dir: str = None) -> Agent:
    """Create reflection agent using AgentTool workaround for Issue #53.
    
    WORKAROUND for ADK Issue #53: Tool use with function calling is unsupported
    https://github.com/google/adk-python/issues/53
    
    Instead of SequentialAgent with tool-equipped sub-agents, use AgentTool to wrap
    individual agents as tools for a root agent.
    """
    
    from google.adk.tools import agent_tool
    from google.adk.tools.google_search_tool import GoogleSearchTool
    from gaia.core.file_processing_tool import GAIAFileProcessingTool
    
    logger.info("🚀 Starting reflection agent creation")
    logger.info(f"📋 Config: model={config.get('model', 'gemini-exp-1206')}, tools={config.get('tools', [])}")
    logger.info(f"📁 GAIA directory: {gaia_dir}")
    
    # Extract configuration
    model = config.get("model", "gemini-exp-1206")
    tools_config = config.get("tools", [])
    instructions = get_default_instructions(config)
    
    logger.info(f"🧠 Model: {model}")
    logger.info(f"🔧 Tools requested: {tools_config}")
    logger.info(f"📝 Instructions loaded: {list(instructions.keys())}")
    
    # Override instructions if provided in config
    if "generator_instruction" in config:
        instructions["generator"] = config["generator_instruction"]
        logger.info("🔄 Override generator instruction from config")
    if "reflector_instruction" in config:
        instructions["reflector"] = config["reflector_instruction"]
        logger.info("🔄 Override reflector instruction from config")
    
    # Create specialized sub-agents with individual tools
    logger.info("🏗️ Creating SearchAgent...")
    search_agent = Agent(
        model=model,
        name="SearchAgent",
        instruction="""You are a Google Search specialist. You will receive a search request string. Use the 'google_search' tool to find relevant information. Always call the google_search tool with the provided query and return the search results."""
    )
    logger.info(f"✅ Created SearchAgent with model: {model}")
    
    # Only add google_search if requested
    if "google_search" in tools_config:
        logger.info("🔍 Adding google_search tool to SearchAgent...")
        from gaia.core.logged_google_search_tool import LoggedGoogleSearchTool
        gs = LoggedGoogleSearchTool()
        search_agent.tools = [gs]
        logger.info(f"✅ Attached logged google_search tool to SearchAgent: {gs.name}")
        logger.info(f"🔧 SearchAgent tools: {[t.name for t in search_agent.tools]}")
    else:
        logger.info("⏭️ Skipping google_search tool (not requested)")
    
    logger.info("⏭️ Skipping FileAgent - CodeAgent will access files directly")
    
    # Store gaia_dir for CodeAgent to access Excel files
    logger.info(f"📁 Storing gaia_dir for CodeAgent access: {gaia_dir}")
    
    logger.info("🏗️ Creating CodeAgent...")
    
    # Create built-in code executor
    from google.adk.code_executors import BuiltInCodeExecutor
    ce = BuiltInCodeExecutor()
    
    code_agent = Agent(
               model=model,
               name="CodeAgent",
               code_executor=ce,  # Set code executor as parameter, not tool
               instruction=f"""You're a specialist in Excel file analysis using Python. 

CRITICAL: Write your own code from scratch. NO PRE-WRITTEN TEMPLATES.

Your job:
1. Extract filename from the user's question
2. Write Python code using openpyxl to load the Excel file
3. Analyze cell colors using openpyxl methods
4. Count the requested color cells
5. Output only the final number

GAIA directory: /Users/test/Desktop/Code/adk-agentic-architectures/gaia/datasets/dry_run

You must figure out:
- How to use openpyxl.load_workbook()
- How to access cell.fill.start_color.rgb
- How to iterate through cells
- How to count matching colors

Write fresh code for each request. No copying templates.

{instructions['generator']}"""
           )

    logger.info(f"✅ Created CodeAgent with model: {model} and code_executor: {type(ce).__name__}")
    logger.info(f"🔧 CodeAgent tools: {[type(t).__name__ for t in code_agent.tools] if hasattr(code_agent, 'tools') else 'No tools'}")
    
    # Create root agent with AgentTool wrappers (workaround for ADK Issue #53)
    logger.info("🏗️ Creating root ReflectionAgent...")
    root_instruction = f"""You are a reflection agent orchestrator for GAIA questions. Use your specialized agents systematically:

AVAILABLE AGENTS:
• SearchAgent: Google search for external information  
• CodeAgent: Direct Excel file analysis using Python

WORKFLOW FOR EXCEL QUESTIONS:
1. Use CodeAgent to directly analyze Excel files from GAIA dataset
2. Use SearchAgent for additional research if needed

{instructions['generator']}
    
After using your agents to analyze the problem, {instructions['reflector']}
    
CRITICAL: Always end your response with just the final answer - no prefixes, just the answer itself."""
    
    tools = []
    if hasattr(search_agent, 'tools') and search_agent.tools:
        logger.info("🔧 Wrapping SearchAgent as AgentTool...")
        search_tool = agent_tool.AgentTool(agent=search_agent)
        tools.append(search_tool)
        logger.info(f"✅ Added SearchAgent as AgentTool: {search_tool.name}")
        logger.info(f"🔍 SearchAgent wrapped with tools: {[t.name for t in search_agent.tools]}")
    else:
        logger.info("⏭️ Skipping SearchAgent (no tools attached)")
    
    # Always add CodeAgent - provides direct file access
    logger.info("🔧 Wrapping CodeAgent as AgentTool...")
    code_tool = agent_tool.AgentTool(agent=code_agent)
    tools.append(code_tool)
    logger.info(f"✅ Added CodeAgent as AgentTool: {code_tool.name}")
    logger.info(f"🐍 CodeAgent has code_executor: {type(code_agent.code_executor).__name__ if code_agent.code_executor else 'None'}")
    
    root_agent = Agent(
        name="ReflectionAgent",
        model=model,
        instruction=root_instruction,
        tools=tools
    )
    
    logger.info(f"🎯 Created ReflectionAgent with {len(tools)} AgentTools")
    logger.info(f"🔧 Root agent tools: {[t.name for t in root_agent.tools]}")
    logger.info(f"🔧 Using AgentTool workaround to avoid ADK Issue #53")
    
    # Log the complete architecture
    logger.info("📊 FINAL ARCHITECTURE:")
    logger.info(f"   Root Agent: {root_agent.name} (model: {model})")
    logger.info(f"   Root Tools: {[t.name for t in root_agent.tools]}")
    for i, tool in enumerate(tools):
        if hasattr(tool, 'agent'):
            logger.info(f"   Tool {i+1}: {tool.name} -> Agent: {tool.agent.name}")
            logger.info(f"     Agent Tools: {[getattr(t, 'name', type(t).__name__) for t in tool.agent.tools]}")
    
    return root_agent