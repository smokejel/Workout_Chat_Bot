"""Interactive demo for the AI Workout Planner conversational graph."""
from dotenv import load_dotenv
from src.models import create_initial_state
from src.graph import create_workout_graph
from src import nodes

# Load environment variables
load_dotenv()


def main():
    """Run interactive demo of the workout planner graph."""
    print("="*60)
    print("AI Workout Planner - Interactive Demo")
    print("="*60)
    print("\nInitializing components...")

    # Initialize LLM and RAG
    nodes.initialize_components(model_provider="openai")

    # Create graph
    graph_app = create_workout_graph()
    print("✓ Graph ready!\n")

    # Create initial state
    state = create_initial_state()

    print("="*60)
    print("Start chatting! Type 'quit' to exit, 'reset' to start over.")
    print("="*60)
    print()

    # Display initial greeting (manually - don't invoke graph on empty state)
    greeting = (
        "👋 Welcome to the AI Workout Planner!\n\n"
        "I can help you find the perfect workout based on your goals. "
        "Tell me:\n"
        "• Which muscle group do you want to train? (chest, back, legs, etc.)\n"
        "• How much time do you have?\n"
        "• What style of workout? (strength, size building, circuit, etc.)\n\n"
        "What are you looking for today?"
    )
    print(f"\nAssistant:\n{greeting}\n")

    # Conversation loop
    while True:
        # Get user input
        user_input = input("You: ").strip()

        if not user_input:
            continue

        if user_input.lower() == 'quit':
            print("\n👋 Thanks for using AI Workout Planner! Stay fit!")
            break

        if user_input.lower() == 'reset':
            print("\n🔄 Resetting conversation...\n")
            state = create_initial_state()

            # Display greeting manually (don't invoke graph)
            print(f"\nAssistant:\n{greeting}\n")
            continue

        # Add user message to state
        state["conversation_history"].append(("user", user_input))

        # Invoke graph
        try:
            print("\n🔄 Processing...\n")
            result = graph_app.invoke(state)
            state = result

            # Get and display last assistant message
            last_assistant_message = None
            for role, message in reversed(state["conversation_history"]):
                if role == "assistant":
                    last_assistant_message = message
                    break

            if last_assistant_message:
                print(f"\nAssistant:\n{last_assistant_message}\n")

            # Debug info (optional - comment out for cleaner output)
            # print(f"[Debug] Current step: {state.get('current_step')}")
            # print(f"[Debug] Intent: muscle={state.get('intent_muscle_group')}, "
            #       f"time={state.get('intent_time_available')}, "
            #       f"style={state.get('intent_style')}")

        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("Try again or type 'reset' to start over.\n")


if __name__ == "__main__":
    main()
