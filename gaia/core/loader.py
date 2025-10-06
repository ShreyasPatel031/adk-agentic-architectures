import json
import os

def load_gaia_tasks(gaia_dir: str):
    """Load GAIA tasks from metadata.jsonl file."""
    metadata_file = os.path.join(gaia_dir, "metadata.jsonl")
    
    with open(metadata_file, "r") as f:
        for line in f:
            task = json.loads(line.strip())
            yield task

def load_gaia_answers(answers_file: str):
    """Load GAIA answers from answers.jsonl file."""
    answers = {}
    with open(answers_file, "r") as f:
        for line in f:
            answer = json.loads(line.strip())
            answers[answer["id"]] = answer["prediction"]
    return answers
