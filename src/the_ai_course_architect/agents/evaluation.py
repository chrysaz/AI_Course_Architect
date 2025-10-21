"""
evaluate_faithfulness.py
------------------------
Evaluates the ProfessorAgent's most recent run.
Overwrites previous results each time.
"""

from the_ai_course_architect.utils.utils import get_llm
from langchain.evaluation import load_evaluator
from dotenv import load_dotenv
import os
import json

load_dotenv()

def load_text(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def evaluate_faithfulness():
    print("\nEvaluating latest generated output...\n")

    raw_data = load_text("outputs/raw_data.txt")
    generated = load_text("outputs/generated_content.txt")

    criteria = {
    "faithfulness": "Does the answer only include information supported by the provided reference/context?",
    
    }


    evaluator_llm = get_llm()
    evaluator = load_evaluator("criteria", criteria=criteria, llm=evaluator_llm)

    result = evaluator.evaluate_strings(input=raw_data, prediction=generated)

    # print("Faithfulness Evaluation Result:")
    # print(f"Score: {result.get('score', 'N/A')}")
    # print(f"Reasoning:\n{result.get('reasoning', 'No reasoning returned.')}\n")

    # Save the result (overwrites old eval file)
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/eval_result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    f.close()
    print("Saved evaluation to outputs/eval_result.json")
    return str(result.get('reasoning', 'No reasoning returned.'))

if __name__ == "__main__":
    evaluate_faithfulness()
