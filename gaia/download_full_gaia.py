#!/usr/bin/env python3
"""
Download Full GAIA Dataset using Hugging Face CLI
"""

import os
import sys
from datasets import load_dataset

def download_gaia():
    """Download the full GAIA dataset."""
    print("🌍 Downloading GAIA dataset from Hugging Face...")
    print("This may take a few minutes...")
    
    try:
        # Load the dataset
        dataset = load_dataset("gaia-benchmark/GAIA")
        
        print("✅ Dataset loaded successfully!")
        print(f"Available splits: {list(dataset.keys())}")
        
        # Create output directory
        output_dir = "gaia/datasets/full"
        os.makedirs(output_dir, exist_ok=True)
        
        # Process each split
        for split_name, split_data in dataset.items():
            print(f"\nProcessing {split_name} split...")
            print(f"Number of examples: {len(split_data)}")
            
            # Create split directory
            split_dir = os.path.join(output_dir, split_name)
            os.makedirs(split_dir, exist_ok=True)
            
            # Save metadata.jsonl
            metadata_file = os.path.join(split_dir, "metadata.jsonl")
            print(f"Saving metadata to {metadata_file}")
            
            with open(metadata_file, "w") as f:
                for i, example in enumerate(split_data):
                    # For GAIA, the metadata is stored in different ways
                    if 'metadata' in example:
                        # If metadata is a string
                        f.write(f"{example['metadata']}\n")
                    elif 'Question' in example:
                        # If metadata is structured
                        metadata_dict = {
                            "id": example.get('id', f"{split_name}_{i}"),
                            "Question": example['Question'],
                            "Level": example.get('Level', 'Unknown'),
                            "category": example.get('category', 'Unknown')
                        }
                        # Add file_name if present
                        if 'file_name' in example:
                            metadata_dict['file_name'] = example['file_name']
                        
                        import json
                        f.write(json.dumps(metadata_dict) + "\n")
            
            # Save answers.jsonl
            answers_file = os.path.join(split_dir, "answers.jsonl")
            print(f"Saving answers to {answers_file}")
            
            with open(answers_file, "w") as f:
                import json
                for i, example in enumerate(split_data):
                    # Extract answer in different ways
                    if 'answer' in example:
                        answer_text = example['answer']
                    elif 'gold_answer' in example:
                        answer_text = example['gold_answer']
                    elif 'prediction' in example:
                        answer_text = example['prediction']
                    else:
                        print(f"Warning: No answer found for example {i}")
                        continue
                    
                    question_id = example.get('id', f"{split_name}_{i}")
                    f.write(json.dumps({"id": question_id, "prediction": answer_text}) + "\n")
            
            print(f"✅ {split_name} saved: {len(split_data)} examples")
        
        print(f"\n🎉 Full GAIA dataset downloaded successfully!")
        print(f"Location: {output_dir}")
        print("\nTo use the full dataset:")
        print(f"python gaia/run_agent.py --agent reflection --full --gaia_dir {output_dir}/dev --workers 10")
        
        return True
        
    except Exception as e:
        print(f"❌ Error downloading dataset: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure you're logged in: huggingface-cli login")
        print("2. Verify you have access to gaia-benchmark/GAIA")
        print("3. Check your internet connection")
        return False

if __name__ == "__main__":
    success = download_gaia()
    sys.exit(0 if success else 1)

