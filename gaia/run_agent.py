#!/usr/bin/env python3
"""
GAIA Agent Runner - Clean directory structure version

Usage:
    python gaia/run_agent.py --agent reflection --dry_run
    python gaia/run_agent.py --agent react --full --workers 10
    python gaia/run_agent.py --agent tool_use --dry_run
"""

import argparse
import os
import sys
import json
import time
import yaml
from importlib import import_module
from dotenv import load_dotenv
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add the project root to the Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)

load_dotenv()

def import_agent(config_path: str, gaia_dir: str = None):
    """Import agent from configuration file."""
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    
    module_path, class_name = config["agent_class"].rsplit(".", 1)
    module = import_module(module_path)
    agent_class = getattr(module, class_name)
    
    # Pass gaia_dir to the adapter if available
    if gaia_dir:
        return agent_class(config, gaia_dir)
    else:
        return agent_class(config)

def load_gaia_tasks(datasets_dir: str):
    """Load GAIA tasks from metadata.jsonl file."""
    metadata_file = os.path.join(datasets_dir, "metadata.jsonl")
    
    with open(metadata_file, "r") as f:
        for line in f:
            task = json.loads(line.strip())
            yield task

def normalize_answer(answer: str) -> str:
    """Normalize answer for comparison."""
    return answer.lower().strip().replace(" ", "").replace("\n", "")

def load_gaia_answers(answers_file: str, metadata_file: str = None, is_predictions: bool = False):
    """Load GAIA answers from answers.jsonl file or from metadata.jsonl if answers.jsonl doesn't exist."""
    answers = {}
    
    # Try to load from answers.jsonl first
    if os.path.exists(answers_file):
        with open(answers_file, "r") as f:
            for line in f:
                answer = json.loads(line.strip())
                answer_key = "prediction"  # Always use 'prediction' key
                task_id = answer.get("id") or answer.get("task_id")
                if task_id:
                    answers[task_id] = answer[answer_key]
    elif metadata_file and os.path.exists(metadata_file):
        # Fall back to extracting answers from metadata.jsonl
        with open(metadata_file, "r") as f:
            for line in f:
                task = json.loads(line.strip())
                task_id = task.get("task_id") or task.get("id")
                if task_id:
                    answers[task_id] = task.get("answer", "?")
    
    return answers

def run_evaluation(predictions_file: str, answers_file: str, datasets_dir: str):
    """Run evaluation and print results."""
    metadata_file = os.path.join(datasets_dir, "metadata.jsonl")
    preds = load_gaia_answers(predictions_file, is_predictions=True)
    golds = load_gaia_answers(answers_file, metadata_file, is_predictions=False)

    # Load tasks to get the level for each question
    # Handle both 'id' and 'task_id' keys for different dataset formats
    tasks = {}
    for task in load_gaia_tasks(datasets_dir):
        task_key = task.get("id") or task.get("task_id")
        if task_key:
            tasks[task_key] = task

    correct_by_level = {}
    total_by_level = {}

    for task_id, pred_answer in preds.items():
        if task_id not in golds or task_id not in tasks:
            continue

        gold_answer = golds[task_id]
        level = tasks[task_id]["Level"]

        # Initialize counters
        if level not in correct_by_level:
            correct_by_level[level] = 0
            total_by_level[level] = 0

        normalized_pred = normalize_answer(pred_answer)
        normalized_gold = normalize_answer(gold_answer)

        if normalized_pred == normalized_gold:
            correct_by_level[level] += 1
        
        total_by_level[level] += 1

    print("GAIA Evaluation Results")
    print("=" * 30)

    total_correct = 0
    total_tasks = 0

    for level in sorted(total_by_level.keys()):
        correct = correct_by_level[level]
        total = total_by_level[level]
        accuracy = (correct / total) * 100 if total > 0 else 0
        print(f"Level {level}: {correct}/{total} ({accuracy:.2f}%)")
        total_correct += correct
        total_tasks += total
    
    overall_accuracy = (total_correct / total_tasks) * 100 if total_tasks > 0 else 0
    print("-" * 30)
    print(f"Overall: {total_correct}/{total_tasks} ({overall_accuracy:.2f}%)")
    print("=" * 30)

def main():
    parser = argparse.ArgumentParser(description="Run GAIA agent evaluation with clean directory structure")
    parser.add_argument("--agent", required=True, help="Agent to run (reflection, react, tool_use)")
    parser.add_argument("--dry_run", action="store_true", help="Run on small subset for testing")


    parser.add_argument("--full", action="store_true", help="Run full evaluation")
    parser.add_argument("--workers", type=int, default=10, help="Number of parallel workers (use 10 for dry run, 40 for full dataset)")
    parser.add_argument("--eval", action="store_true", help="Only run evaluation on existing results")
    parser.add_argument("--gaia_dir", default=None, help="GAIA dataset directory (default: uses small test set)")
    
    args = parser.parse_args()

    # Allow eval flag without auto-conversion
    if args.eval and args.dry_run:
        print("🔄 Detected --eval flag with --dry_run - overriding to run fresh dry run")
        args.eval = False
        print("✅ Auto-converted evaluation to fresh dry run")

    # Define paths
    agent_dir = os.path.join(os.path.dirname(__file__), f"agents/{args.agent}")
    config_dir = os.path.join(os.path.dirname(__file__), f"configs/{args.agent}")
    results_dir = os.path.join(os.path.dirname(__file__), f"results/{args.agent}")
    
    # Dataset selection: dry_run uses subset, full uses complete dataset
    if args.dry_run:
        # Dry run: use subset of full GAIA dataset (25 questions)
        datasets_dir = os.path.join(os.path.dirname(__file__), "datasets/dry_run")
        print(f"🧪 DRY RUN: Using subset dataset: {datasets_dir}")
    elif args.gaia_dir:
        # Custom dataset path provided
        datasets_dir = args.gaia_dir
        print(f"Using custom GAIA dataset: {datasets_dir}")
    else:
        # Full GAIA dataset (300 questions)
        datasets_dir = os.path.join(os.path.dirname(__file__), "datasets/full/GAIA/2023/test")
        print(f"🚀 FULL RUN: Using complete GAIA dataset: {datasets_dir}")
    
    config_file = os.path.join(config_dir, "agent.yaml")
    results_file = os.path.join(results_dir, f"{args.agent}_results.jsonl")
    answers_file = os.path.join(datasets_dir, "answers.jsonl")

    # Validate paths
    if not os.path.exists(config_file):
        print(f"Error: Config file not found: {config_file}")
        sys.exit(1)
    
    if not os.path.exists(datasets_dir):
        print(f"Error: Dataset directory not found: {datasets_dir}")
        sys.exit(1)

    # Create results directory if it doesn't exist
    os.makedirs(results_dir, exist_ok=True)

    # Quick evaluation only
    if args.eval:
        if not os.path.exists(results_file):
            print(f"Error: Results file not found: {results_file}")
            sys.exit(1)
        run_evaluation(results_file, answers_file, datasets_dir)
        return

    # Ensure either dry_run or full is specified
    if not args.dry_run and not args.full:
        print("Error: Must specify either --dry_run or --full")
        sys.exit(1)

    # Load tasks
    print(f"Loading tasks from {datasets_dir}...")
    tasks = list(load_gaia_tasks(datasets_dir))
    
    print(f"Running on {len(tasks)} tasks")
    print(f"🔧 Using {args.workers} workers")

    def run_task(task):
        start_time = time.time()
        
        # Agent needs to be created per-thread with gaia_dir for file processing
        agent = import_agent(config_file, datasets_dir)
        
        prompt = task["Question"]
        if task.get("file_name"):
            prompt += f"\n\nUse the file: {task['file_name']}"
        
        answer = agent.process_message(prompt)
        
        wall_time_ms = (time.time() - start_time) * 1000

        log_entry = {
            "id": task.get("id") or task.get("task_id"),
            "prediction": str(answer).strip(),
            "level": task["Level"],
            "category": task.get("category", "Unknown"),
            "wall_time_ms": wall_time_ms,
            "architecture": args.agent,
            "config_file": config_file,
        }
        
        # Capture detailed agent logs if available
        if hasattr(agent, 'get_latest_logs'):
            try:
                agent_logs = agent.get_latest_logs()
                log_entry["agent_logs"] = agent_logs
                log_entry["agent_log_count"] = len(agent_logs) if agent_logs else 0
            except Exception as e:
                log_entry["agent_logs_error"] = str(e)
        
        return log_entry

    # Run evaluation
    print(f"Running {args.agent} agent...")
    results = []
    
    if args.workers > 1:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(run_task, task) for task in tasks]
            for future in tqdm(as_completed(futures), total=len(tasks), desc=f"Running {args} agent"):
                results.append(future.result())
    else:
        for task in tqdm(tasks, desc=f"Running {args.agent} agent"):
            results.append(run_task(task))

    # Save results
    print(f"Saving results to {results_file}...")
    with open(results_file, "w") as f:
        for result in results:
            f.write(json.dumps(result) + "\n")

    print(f"Completed! Results saved to {results_file}")
    
    # Save detailed logs if we ran any tasks
    if results:
        save_detailed_logs(results, results_dir, args.agent)
    
    # Run evaluation
    print("\nRunning evaluation...")
    run_evaluation(results_file, answers_file, datasets_dir)

def save_detailed_logs(results: list, results_dir: str, agent_name: str):
    """Save detailed conversation logs for analysis."""
    log_file = os.path.join(results_dir, f"{agent_name}_detailed_logs.jsonl")
    
    detailed_logs = []
    for result in results:
        if "agent_logs" in result and result["agent_logs"]:
            log_entry = {
                "task_id": result["id"],
                "level": result["level"], 
                "question_preview": "Complex question",  # We could parse this from task
                "final_prediction": result["prediction"],
                "prediction_length": len(result["prediction"]),
                "conversation_logs": result["agent_logs"],
                "wall_time_ms": result["wall_time_ms"]
            }
            detailed_logs.append(log_entry)
    
    if detailed_logs:
        with open(log_file, "w") as f:
            for log in detailed_logs:
                f.write(json.dumps(log) + "\n")
        
        print(f"📊 Detailed conversation logs saved to: {log_file}")
        print(f"   Captured {len(detailed_logs)} detailed conversations")
    else:
        print("⚠️  No detailed logs captured")

if __name__ == "__main__":
    main()