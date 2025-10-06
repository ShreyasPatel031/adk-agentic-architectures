"""
Logged wrapper for Google Search Tool to track tool calls.
"""

import logging
from google.adk.tools.google_search_tool import GoogleSearchTool

logger = logging.getLogger(__name__)

class LoggedGoogleSearchTool(GoogleSearchTool):
    """Google Search Tool with detailed logging."""
    
    def __init__(self):
        super().__init__()
        logger.info(f"🔍 Created LoggedGoogleSearchTool: {self.name}")
    
    async def run_async(self, *, args, tool_context):
        """Run Google Search with detailed logging."""
        logger.info(f"🔍 GoogleSearchTool.run_async called with args: {args}")
        logger.info(f"📋 Tool context: {type(tool_context).__name__}")
        
        # Log the search query
        query = args.get('query', '') if isinstance(args, dict) else str(args)
        logger.info(f"🔍 Search query: {query}")
        
        try:
            # Call the parent method
            result = await super().run_async(args=args, tool_context=tool_context)
            
            # Log the result
            if isinstance(result, dict):
                logger.info(f"✅ Search completed. Result keys: {list(result.keys())}")
                if 'results' in result:
                    logger.info(f"📊 Found {len(result['results'])} search results")
            else:
                logger.info(f"✅ Search completed. Result type: {type(result)}")
                logger.info(f"📊 Result length: {len(str(result))}")
            
            # Log full search results to execution logger
            from gaia.agents.adk_agent_adapter import execution_logger
            execution_logger.info(f"🔍 GOOGLE SEARCH RESULT for query: {query}")
            execution_logger.info(f"   Result type: {type(result)}")
            execution_logger.info(f"   Full result: {result}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Google Search error: {str(e)}")
            raise
