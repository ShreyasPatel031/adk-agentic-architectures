import sys
import os
import asyncio
import uuid
import importlib.util
import logging
import json
from datetime import datetime

# Add the project root to the Python path to enable imports from adk-agentic-architectures
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, project_root)

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.artifacts import InMemoryArtifactService
from google.genai import types

# Create detailed execution logger
execution_logger = logging.getLogger('execution_trace')
execution_logger.setLevel(logging.INFO)
if not execution_logger.handlers:
    # Create logs directory if it doesn't exist
    os.makedirs('gaia/logs', exist_ok=True)
    
    # Create file handler for detailed execution logs
    fh = logging.FileHandler(f'gaia/logs/agent_execution_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    fh.setLevel(logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    
    # Add handler to logger
    execution_logger.addHandler(fh)

class AdkAgentAdapter:
    def __init__(self, config: dict, gaia_dir: str = None):
        # Handle the special case of importing from adk-agentic-architectures
        agent_module_path = config["create_agent_func"]
        
        # Handle the special case for adk-agentic-architectures with numbered directories
        if agent_module_path.startswith("adk_agentic_architectures."):
            # Convert adk_agentic_architectures.01_reflection.reflection_agent.create_reflection_agent
            # to direct file import
            parts = agent_module_path.split(".")
            directory = parts[1]  # e.g., "01_reflection"
            module_name = parts[2]  # e.g., "reflection_agent"
            func_name = parts[3]  # e.g., "create_reflection_agent"
            
            # Build the file path
            module_file_path = os.path.join(project_root, "adk-agentic-architectures", directory, f"{module_name}.py")
            
            # Load the module from file
            spec = importlib.util.spec_from_file_location(module_name, module_file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        else:
            from importlib import import_module
            module_path, func_name = agent_module_path.rsplit(".", 1)
            module = import_module(module_path)
        
        create_agent_func = getattr(module, func_name)
        
        # Handle different function signatures
        if func_name == "create_reflection_agent":
            # Simple function that takes config dict and optional gaia_dir
            if gaia_dir:
                self.agent = create_agent_func(config, gaia_dir)
            else:
                self.agent = create_agent_func(config)
        elif func_name == "build_agent_from_config":
            # Function that takes structured config object
            if "agent_config" in config:
                # Use the config classes from the loaded module
                SubAgentConfig = getattr(module, 'SubAgentConfig')
                WorkflowAgentConfig = getattr(module, 'WorkflowAgentConfig')
                
                agent_config_dict = config["agent_config"]
                
                def build_config_recursively(config_dict):
                    if "architecture" in config_dict:
                        # This is a WorkflowAgentConfig
                        sub_agent_configs = []
                        for sub in config_dict.get("sub_agents", []):
                            sub_agent_configs.append(build_config_recursively(sub))
                        
                        return WorkflowAgentConfig(
                            name=config_dict["name"],
                            architecture=config_dict["architecture"],
                            sub_agents=sub_agent_configs,
                            max_iterations=config_dict.get("max_iterations")
                        )
                    else:
                        # This is a SubAgentConfig
                        return SubAgentConfig(**config_dict)
                
                workflow_config = build_config_recursively(agent_config_dict)
                self.agent = create_agent_func(workflow_config)
            else:
                self.agent = create_agent_func(config)
        else:
            # Default case
            self.agent = create_agent_func(config)

    def process_message(self, message: str) -> str:
        import logging
        logger = logging.getLogger(__name__)
        
        print(f"\n🔍 PROCESSING QUESTION: {message[:150]}...")
        logger.info(f"🔍 Processing question: {message[:100]}...")
        
        conversation_log = {
            "input_message": message[:200] + "..." if len(message) > 200 else message,
            "generator_output": "",
            "reflector_output": "", 
            "final_response": "",
            "response_length": 0
        }
        
        async def run_agent_async():
            logger.info("🚀 Starting agent execution")
            execution_logger.info("=" * 100)
            execution_logger.info(f"🚀 STARTING AGENT EXECUTION - {datetime.now()}")
            execution_logger.info(f"📝 INPUT MESSAGE: {message}")
            execution_logger.info("=" * 100)
            
            session_service = InMemorySessionService()
            app_name = "gaia-benchmark"
            user_id = str(uuid.uuid4())
            session_id = str(uuid.uuid4())
            
            logger.info(f"📋 Session: {app_name}, User: {user_id[:8]}..., Session: {session_id[:8]}...")
            execution_logger.info(f"📋 Session: {app_name}, User: {user_id[:8]}..., Session: {session_id[:8]}...")
            
            session = await session_service.create_session(app_name=app_name, user_id=user_id, session_id=session_id)
            
            # Add artifact service for proper file handling
            artifact_service = InMemoryArtifactService()
            runner = Runner(agent=self.agent, app_name=app_name, session_service=session_service, artifact_service=artifact_service)
            
            logger.info(f"🤖 Agent type: {type(self.agent).__name__}")
            logger.info(f"🔧 Agent name: {getattr(self.agent, 'name', 'Unknown')}")
            logger.info(f"🧠 Agent model: {getattr(self.agent, 'model', 'Unknown')}")
            logger.info(f"🛠️ Agent tools: {[t.name for t in getattr(self.agent, 'tools', [])]}")
            
            execution_logger.info(f"🤖 Agent type: {type(self.agent).__name__}")
            execution_logger.info(f"🔧 Agent name: {getattr(self.agent, 'name', 'Unknown')}")
            execution_logger.info(f"🧠 Agent model: {getattr(self.agent, 'model', 'Unknown')}")
            execution_logger.info(f"🛠️ Agent tools: {[t.name for t in getattr(self.agent, 'tools', [])]}")
            
            # Log detailed tool information
            for i, tool in enumerate(getattr(self.agent, 'tools', [])):
                execution_logger.info(f"   Tool {i+1}: {tool.name} ({type(tool).__name__})")
                if hasattr(tool, 'agent'):
                    execution_logger.info(f"     -> Wrapped Agent: {tool.agent.name}")
                    execution_logger.info(f"     -> Agent Model: {getattr(tool.agent, 'model', 'Unknown')}")
                    execution_logger.info(f"     -> Agent Tools: {[t.name for t in getattr(tool.agent, 'tools', [])]}")
                    if hasattr(tool.agent, 'code_executor') and tool.agent.code_executor:
                        execution_logger.info(f"     -> Code Executor: {type(tool.agent.code_executor).__name__}")
            
            content = types.Content(role='user', parts=[types.Part(text=message)])
            logger.info("📤 Sending message to agent...")
            execution_logger.info("📤 Sending message to agent...")
            
            final_answer = ""
            event_count = 0
            step_log = []
            
            logger.info("⏳ Starting event loop...")
            execution_logger.info("⏳ Starting event loop...")
            
            async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
                event_count += 1
                logger.info(f"📨 Received event #{event_count}: {type(event).__name__}")
                logger.info(f"🔍 Event type: {event.__class__.__name__}")
                logger.info(f"🔍 Event is_final_response: {event.is_final_response()}")
                
                execution_logger.info("-" * 80)
                execution_logger.info(f"📨 EVENT #{event_count}: {type(event).__name__}")
                execution_logger.info(f"🔍 Event type: {event.__class__.__name__}")
                execution_logger.info(f"🔍 Event is_final_response: {event.is_final_response()}")
                
                if event.is_final_response():
                    logger.info("✅ Final response event received")
                    execution_logger.info("✅ FINAL RESPONSE EVENT RECEIVED")
                    
                    if event.content and event.content.parts:
                        # Check for function calls in the response
                        for i, part in enumerate(event.content.parts):
                            logger.info(f"📝 Part {i}: {type(part)}")
                            execution_logger.info(f"📝 Part {i}: {type(part)}")
                            
                            if hasattr(part, 'function_call'):
                                logger.info(f"🔧 Function call found in part {i}: {part.function_call}")
                                execution_logger.info(f"🔧 Function call found in part {i}: {part.function_call}")
                            if hasattr(part, 'text'):
                                logger.info(f"📝 Text in part {i}: {part.text[:100]}...")
                                execution_logger.info(f"📝 Text in part {i}: {part.text}")
                        
                        response = event.content.parts[0].text
                        logger.info(f"📝 Response content type: {type(response)}")
                        logger.info(f"📏 Response length: {len(response) if response else 0}")
                        
                        execution_logger.info("=" * 80)
                        execution_logger.info("🎯 FINAL RESPONSE:")
                        execution_logger.info(f"📝 Response content type: {type(response)}")
                        execution_logger.info(f"📏 Response length: {len(response) if response else 0}")
                        execution_logger.info(f"📝 Response content: {response}")
                        execution_logger.info("=" * 80)
                        
                        # Handle case where response might be None
                        if response is None:
                            response = ""
                            logger.warning("⚠️ Response was None, converting to empty string")
                            execution_logger.warning("⚠️ Response was None, converting to empty string")
                        
                        # For AgentTool approach, we only get one final response from the root agent
                        # The root agent handles both generation and reflection internally
                        conversation_log["generator_output"] = response  # Root agent's full response
                        conversation_log["reflector_output"] = response  # Same response (already processed)
                        conversation_log["final_response"] = response
                        conversation_log["response_length"] = len(response)
                        
                        print(f"\n🔧 ROOT AGENT OUTPUT ({len(response)} chars):")
                        print(f"   {response}")
                        logger.info(f"📤 Root agent output logged: {len(response)} characters")
                        
                        final_answer = response
                        logger.info("🛑 Breaking event loop after final response")
                        execution_logger.info("🛑 Breaking event loop after final response")
                        break  # Only one response expected from root agent
                    else:
                        logger.warning("⚠️ Final response event has no content or parts")
                        execution_logger.warning("⚠️ Final response event has no content or parts")
                else:
                    logger.info(f"⏭️ Non-final response event, continuing...")
                    execution_logger.info(f"⏭️ Non-final response event, continuing...")
                    
                    # Log ALL parts from this event
                    if hasattr(event, 'content') and event.content and event.content.parts:
                        execution_logger.info(f"📦 Event has {len(event.content.parts)} parts")
                        for part_idx, part in enumerate(event.content.parts):
                            if hasattr(part, 'text') and part.text:
                                execution_logger.info(f"📝 Part {part_idx} TEXT: {part.text}")
                            if hasattr(part, 'executable_code'):
                                execution_logger.info(f"💻 Part {part_idx} EXECUTABLE_CODE: {part.executable_code}")
                            if hasattr(part, 'code_execution_result'):
                                execution_logger.info(f"✅ Part {part_idx} CODE_RESULT: {part.code_execution_result}")
                    
                    # Check for function calls in non-final responses too
                    if hasattr(event, 'content') and event.content and event.content.parts:
                        for i, part in enumerate(event.content.parts):
                            if hasattr(part, 'function_call') and part.function_call:
                                logger.info(f"🔧 Function call found in non-final part {i}: {part.function_call}")
                                execution_logger.info(f"🔧 FUNCTION CALL FOUND:")
                                execution_logger.info(f"   Function: {getattr(part.function_call, 'name', 'Unknown')}")
                                execution_logger.info(f"   Args: {getattr(part.function_call, 'args', {})}")
                                
                                # Log the step
                                step_info = {
                                    "step": event_count,
                                    "type": "function_call",
                                    "function": getattr(part.function_call, 'name', 'Unknown'),
                                    "args": getattr(part.function_call, 'args', {}),
                                    "timestamp": datetime.now().isoformat()
                                }
                                step_log.append(step_info)
                                execution_logger.info(f"📋 Step logged: {json.dumps(step_info, indent=2)}")
                                
                            if hasattr(part, 'text') and part.text:
                                logger.info(f"📝 Non-final text in part {i}: {part.text[:100]}...")
                                execution_logger.info(f"📝 Non-final text in part {i}: {part.text}")
            
            logger.info(f"🏁 Event loop completed. Total events: {event_count}")
            logger.info(f"📊 Final answer length: {len(final_answer)}")
            
            execution_logger.info("=" * 100)
            execution_logger.info("🏁 EXECUTION COMPLETED")
            execution_logger.info(f"📊 Total events: {event_count}")
            execution_logger.info(f"📊 Final answer length: {len(final_answer)}")
            execution_logger.info(f"📊 Steps logged: {len(step_log)}")
            
            # Save complete execution trace
            execution_trace = {
                "timestamp": datetime.now().isoformat(),
                "input_message": message,
                "final_answer": final_answer,
                "total_events": event_count,
                "steps": step_log,
                "agent_info": {
                    "type": type(self.agent).__name__,
                    "name": getattr(self.agent, 'name', 'Unknown'),
                    "model": getattr(self.agent, 'model', 'Unknown'),
                    "tools": [t.name for t in getattr(self.agent, 'tools', [])]
                }
            }
            
            # Save to JSON file
            trace_file = f'gaia/logs/execution_trace_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            with open(trace_file, 'w') as f:
                json.dump(execution_trace, f, indent=2)
            
            execution_logger.info(f"💾 Execution trace saved to: {trace_file}")
            execution_logger.info("=" * 100)
            
            return final_answer

        logger.info("🔄 Starting async execution...")
        result = asyncio.run(run_agent_async())
        logger.info(f"✅ Async execution completed. Result length: {len(result) if result else 0}")
        
        print(f"\n✅ FINAL ANSWER: {result}")
        print(f"=" * 80)
        
        self.latest_logs = [conversation_log]
        logger.info(f"📋 Conversation log updated with {len(conversation_log)} fields")
        
        return result
    
    def get_latest_logs(self):
        """Get logs from the most recent conversation."""
        return getattr(self, 'latest_logs', [])
