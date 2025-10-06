"""
ADK tool for processing GAIA dataset files.
This tool allows agents to access and process various file types from the GAIA dataset.
"""

import logging
from typing import Any, Dict
from google.adk.tools import BaseTool
from google.adk.tools.tool_context import ToolContext
from .file_processor import GAIAFileProcessor

logger = logging.getLogger(__name__)

class GAIAFileProcessingTool(BaseTool):
    """Tool for processing GAIA dataset files."""
    
    def __init__(self, gaia_dir: str):
        super().__init__(
            name="gaia_file_processor",
            description="Process files from the GAIA dataset. Supports PDF, MP3, PNG, JSON, MOV, TXT, XML, XLSX, CSV, DOCX, PPTX, JPG, M4A and other formats."
        )
        self.gaia_processor = GAIAFileProcessor(gaia_dir)
    
    async def run_async(self, *, args: Dict[str, Any], tool_context: ToolContext) -> Any:
        """
        Process a file from the GAIA dataset.
        
        Args:
            args: Dictionary containing:
                - filename: Name of the file to process (required)
                - action: Action to perform (default: "get_content")
                    - "get_content": Get file content
                    - "list_files": List all files
                    - "get_files_by_type": Get files by extension
        
        Returns:
            Dictionary with file information and content
        """
        logger.info(f"🔧 GAIAFileProcessingTool.run_async called with args: {args}")
        logger.info(f"📋 Tool context: {type(tool_context).__name__}")
        
        try:
            action = args.get("action", "get_content")
            logger.info(f"🎯 Action requested: {action}")
            
            if action == "list_files":
                logger.info("📂 Listing all files...")
                files = self.gaia_processor.get_file_list()
                logger.info(f"📊 Found {len(files)} files")
                return {
                    "status": "success",
                    "action": "list_files",
                    "total_files": len(files),
                    "files": files
                }
            
            elif action == "get_files_by_type":
                extension = args.get("extension", "")
                logger.info(f"🔍 Getting files by extension: {extension}")
                if not extension:
                    logger.warning("⚠️ extension parameter missing")
                    return {
                        "status": "error",
                        "message": "Extension parameter required for get_files_by_type action"
                    }
                files = self.gaia_processor.get_files_by_extension(extension)
                logger.info(f"📊 Found {len(files)} files with extension {extension}")
                return {
                    "status": "success",
                    "action": "get_files_by_type",
                    "extension": extension,
                    "files": files,
                    "count": len(files)
                }
            
            elif action == "get_content":
                filename = args.get("filename")
                logger.info(f"📄 Getting content for file: {filename}")
                if not filename:
                    logger.warning("⚠️ filename parameter missing")
                    return {
                        "status": "error",
                        "message": "Filename parameter required for get_content action"
                    }
                
                logger.info(f"🔧 Processing file: {filename}")
                result = self.gaia_processor.get_file_content(filename)
                
                # Log the result for debugging
                if result.get("status") == "success":
                    content_type = result.get("content_type", "unknown")
                    content_preview = str(result.get("content", ""))[:200] + "..." if len(str(result.get("content", ""))) > 200 else str(result.get("content", ""))
                    logger.info(f"✅ Successfully processed {filename} as {content_type}")
                    logger.info(f"📄 Content preview: {content_preview}")
                    
                    # Log full content to execution logger
                    from gaia.agents.adk_agent_adapter import execution_logger
                    execution_logger.info(f"📁 FILE PROCESSING RESULT for {filename}:")
                    execution_logger.info(f"   Status: {result.get('status')}")
                    execution_logger.info(f"   Content Type: {content_type}")
                    execution_logger.info(f"   File Size: {result.get('file_size', 'Unknown')}")
                    execution_logger.info(f"   Full Content: {result.get('content', '')}")
                    execution_logger.info(f"   Sheets: {result.get('sheets', [])}")
                    execution_logger.info(f"   Sheet Info: {result.get('sheet_info', {})}")
                else:
                    logger.warning(f"❌ Failed to process {filename}: {result.get('message')}")
                    from gaia.agents.adk_agent_adapter import execution_logger
                    execution_logger.warning(f"❌ FILE PROCESSING FAILED for {filename}: {result.get('message')}")
                
                logger.info(f"🔧 Returning result: {result}")
                return result
            
            else:
                return {
                    "status": "error",
                    "message": f"Unknown action: {action}. Supported actions: get_content, list_files, get_files_by_type"
                }
        
        except Exception as e:
            logger.exception(f"Error in GAIAFileProcessingTool: {e}")
            return {
                "status": "error",
                "message": f"Tool execution failed: {str(e)}"
            }
    
    def _get_declaration(self):
        """Get function declaration for the tool."""
        from google.genai import types
        
        return types.FunctionDeclaration(
            name=self.name,
            description=self.description,
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "action": types.Schema(
                        type=types.Type.STRING,
                        description="Action to perform: 'get_content', 'list_files', or 'get_files_by_type'",
                        enum=["get_content", "list_files", "get_files_by_type"]
                    ),
                    "filename": types.Schema(
                        type=types.Type.STRING,
                        description="Name of the file to process (required for get_content action)"
                    ),
                    "extension": types.Schema(
                        type=types.Type.STRING,
                        description="File extension to filter by (required for get_files_by_type action, e.g., '.pdf', 'xlsx')"
                    )
                },
                required=["action"]
            )
        )
