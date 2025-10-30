"""Manual test script to verify the demo works with iterative info gathering."""
from dotenv import load_dotenv
from src.models import create_initial_state
from src.graph import create_workout_graph
from src import nodes

load_dotenv()

print("Initializing components...")
nodes.initialize_components(model_provider="openai")
graph = create_workout_graph()
print("✓ Components initialized\n")

# Simulate multi-turn conversation
state = create_initial_state()

print("="*60)
print("Test 1: User provides only muscle group")
print("="*60)

# Turn 1: User says "legs"
print("\nUser: I want to develop my legs")
state["conversation_history"].append(("user", "I want to develop my legs"))

result = graph.invoke(state)
state = result

# Check what happened
print(f"Current step: {state.get('current_step')}")
print(f"Extracted muscle: {state.get('intent_muscle_group')}")
print(f"Extracted time: {state.get('intent_time_available')}")
print(f"Extracted style: {state.get('intent_style')}")

# Get last assistant message
for role, msg in reversed(state["conversation_history"]):
    if role == "assistant":
        print(f"\nAssistant: {msg[:100]}...")
        break

# Turn 2: User provides time
print("\n" + "="*60)
print("Test 2: User provides time")
print("="*60)
print("\nUser: 45 minutes")
state["conversation_history"].append(("user", "45 minutes"))

result = graph.invoke(state)
state = result

print(f"Current step: {state.get('current_step')}")
print(f"Extracted time: {state.get('intent_time_available')}")

# Get last assistant message
for role, msg in reversed(state["conversation_history"]):
    if role == "assistant":
        print(f"\nAssistant: {msg[:100]}...")
        break

# Turn 3: User provides style
print("\n" + "="*60)
print("Test 3: User provides style")
print("="*60)
print("\nUser: strength training")
state["conversation_history"].append(("user", "strength training"))

result = graph.invoke(state)
state = result

print(f"Current step: {state.get('current_step')}")
print(f"Extracted style: {state.get('intent_style')}")
print(f"Retrieved workouts: {len(state.get('retrieved_workouts', []))}")

# Get last assistant message
for role, msg in reversed(state["conversation_history"]):
    if role == "assistant":
        print(f"\nAssistant: {msg[:200]}...")
        break

print("\n" + "="*60)
print("✓ Test completed successfully!")
print("="*60)
