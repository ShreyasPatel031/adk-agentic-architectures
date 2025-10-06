import argparse
import json
import os
import sys
import time
import yaml
from importlib import import_module
from dotenv import load_dotenv
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add the project root to the Python path to enable imports from adk-agentic-architectures
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)

load_dotenv()

from gaia.loader import load_gaia_tasks

def import_agent(config: dict):
    module_path, class_name = config["agent_class"].rsplit(".", 1)
    module = import_module(module_path)
    agent_class = getattr(module, class_name)
    return agent_class(config)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gaia_dir", required=True, help="Path to GAIA dataset directory")
    parser.add_argument("--config", required=True, help="Path to agent config YAML file")
    parser.add_argument("--architecture", required=True, help="Name of the architecture being run (e.g., single, react)")
    parser.add_argument("--out_dir", default=".", help="Directory to write results JSONL file")
    parser.add_argument("--dry_run", action="store_true", help="Run on a small subset of tasks for testing.")
    parser.add_argument("--num_workers", type=int, default=1, help="Number of parallel workers to use.")
    args = parser.parse_args()

    output_path = os.path.join(args.out_dir, f"{args.architecture}_dev.jsonl")

    with open(args.config, "r") as f:
        config = yaml.safe_load(f)

    tasks = list(load_gaia_tasks(args.gaia_dir))

    if args.dry_run:
        tasks = tasks[:5]

    def run_task(task):
        start_time = time.time()
        
        # Agent needs to be created per-thread
        agent = import_agent(config)
        
        prompt = task["Question"]
        if task.get("file_name"):
            prompt += f"\n\nUse the file: {task['file_name']}"
        
        answer = agent.process_message(prompt)
        
        wall_time_ms = (time.time() - start_time) * 1000

        log_entry = {
            "id": task["id"],
            "prediction": str(answer).strip(),
            "level": task["Level"],
            "category": task.get("category", "Unknown"),
            "wall_time_ms": wall_time_ms,
            "num_llm_calls": 0, # Placeholder
            "input_tokens": 0, # Placeholder
            "output_tokens": 0, # Placeholder
            "tool_tokens": 0, # Placeholder
            "num_tool_calls": 0, # Placeholder
            "peak_context_tokens": 0, # Placeholder
            "architecture": config.get("architecture", "unknown"),
            "config_id": args.config,
        }
        return log_entry

    with open(output_path, "w") as f:
        if args.num_workers > 1:
            with ThreadPoolExecutor(max_workers=args.num_workers) as executor:
                futures = [executor.submit(run_task, task) for task in tasks]
                for future in tqdm(as_completed(futures), total=len(tasks), desc=f"Running {args.config}"):
                    f.write(json.dumps(future.result()) + "\n")
        else:
            for task in tqdm(tasks, desc=f"Running {args}"):
                f.write(json.dumps(run_task(task)) + "\n")

if __name__ == "__main__":
    main()
