import argparse
import json
import os
from collections import defaultdict

from gaia.loader import load_gaia_answers, load_gaia_tasks
from gaia.normalize import normalize_answer

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pred", required=True, help="Path to predictions JSONL file")
    parser.add_argument("--gold", required=True, help="Path to gold answers JSONL file")
    args = parser.parse_args()

    preds = load_gaia_answers(args.pred)
    golds = load_gaia_answers(args.gold)

    # Load tasks to get the level for each question
    gaia_dir = os.path.dirname(args.gold)
    tasks = {task["id"]: task for task in load_gaia_tasks(gaia_dir)}

    correct_by_level = defaultdict(int)
    total_by_level = defaultdict(int)

    for task_id, pred_answer in preds.items():
        if task_id not in golds:
            print(f"Warning: Task ID {task_id} found in predictions but not in gold answers.")
            continue
        
        if task_id not in tasks:
            print(f"Warning: Task ID {task_id} found in predictions but not in tasks metadata.")
            continue

        gold_answer = golds[task_id]
        level = tasks[task_id]["Level"]

        normalized_pred = normalize_answer(pred_answer)
        normalized_gold = normalize_answer(gold_answer)

        if normalized_pred == normalized_gold:
            correct_by_level[level] += 1
        
        total_by_level[level] += 1

    print("GAIA Local Evaluation Results")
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

if __name__ == "__main__":
    main()
