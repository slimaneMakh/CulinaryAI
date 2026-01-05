from src.recipe_agent import CulinaryAISystem

query = "lemon garlic chicken thighs"

system = CulinaryAISystem()

def run_example(label: str, q: str):
    print(f"--- {label} ---")
    response = system.chat(q)
    print(f"Response (truncated):\n{response[:600]}\n")

run_example("Debugging run 1", query)
# run_example("Debugging run 2", "a quick breakfast recipe")