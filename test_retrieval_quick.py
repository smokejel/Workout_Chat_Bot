"""Quick test to verify retrieval works with the demo scenarios."""
from dotenv import load_dotenv
from src.models import create_initial_state
from src.graph import create_workout_graph
from src import nodes

load_dotenv()

print("Initializing...")
nodes.initialize_components(model_provider="openai")
graph = create_workout_graph()

# Test scenarios from user's demo
test_cases = [
    "I would like to develop my legs. I have about 45 minutes. Circuit training is good",
    "chest, strength, 45 minutes",
    "back workout",
    "I want to train arms"
]

for i, user_input in enumerate(test_cases, 1):
    print(f"\n{'='*60}")
    print(f"Test {i}: {user_input}")
    print('='*60)

    state = create_initial_state()
    state["conversation_history"].append(("user", user_input))

    try:
        result = graph.invoke(state)

        # Check what happened
        muscle = result.get('intent_muscle_group')
        style = result.get('intent_style')
        workouts = result.get('retrieved_workouts', [])
        step = result.get('current_step')

        print(f"Extracted: muscle={muscle}, style={style}")
        print(f"Step: {step}")
        print(f"Workouts found: {len(workouts)}")

        # Get last assistant message
        for role, msg in reversed(result["conversation_history"]):
            if role == "assistant":
                print(f"\nAssistant: {msg[:150]}...")
                break

    except Exception as e:
        print(f"ERROR: {e}")

print(f"\n{'='*60}")
print("✓ All tests completed")
print('='*60)
