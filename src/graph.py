"""LangGraph workflow construction for workout recommendations."""
from langgraph.graph import StateGraph, END
from src.models import WorkoutGraphState
from src import nodes

try:
    from IPython.display import Image, display
    IPYTHON_AVAILABLE = True
except ImportError:
    IPYTHON_AVAILABLE = False


def create_workout_graph():
    """Create and compile the workout recommendation graph.

    The graph manages the conversational flow from greeting through
    intent extraction, information gathering, workout retrieval,
    and presentation.

    Returns:
        Compiled StateGraph ready for invocation
    """
    # Create graph with state type
    graph = StateGraph(WorkoutGraphState)

    # Add all nodes
    # Note: greet_user node is not used - greeting handled manually in demo/app
    graph.add_node("extract_intent", nodes.extract_intent)
    graph.add_node("ask_info", nodes.ask_missing_info)
    graph.add_node("retrieve", nodes.retrieve_workouts)
    graph.add_node("present_single", nodes.present_single_workout)
    graph.add_node("present_options", nodes.present_multiple_options)
    graph.add_node("select_option", nodes.select_workout_option)
    graph.add_node("explain", nodes.explain_exercise)
    graph.add_node("no_match", nodes.handle_no_match)
    graph.add_node("error", nodes.handle_error)

    # Set entry point
    # Note: Greeting is handled manually in the demo/app
    # The workflow starts at extract_intent when user provides input
    graph.set_entry_point("extract_intent")

    # Unconditional edges
    graph.add_edge("present_options", "select_option")
    graph.add_edge("select_option", "present_single")

    # Add edges to END
    # Note: ask_info goes to END (not back to extract_intent) because
    # we wait for user response BETWEEN graph invocations, not within them
    graph.add_edge("ask_info", END)
    graph.add_edge("present_single", END)
    graph.add_edge("explain", END)
    graph.add_edge("no_match", END)
    graph.add_edge("error", END)

    # Add conditional edges
    graph.add_conditional_edges(
        "extract_intent",
        nodes.should_ask_more_info,
        {
            "ask_missing_info": "ask_info",
            "retrieve_workouts": "retrieve"
        }
    )

    graph.add_conditional_edges(
        "retrieve",
        nodes.route_after_retrieval,
        {
            "handle_error": "error",
            "handle_no_match": "no_match",
            "explain_exercise": "explain",
            "present_single_workout": "present_single",
            "present_multiple_options": "present_options"
        }
    )

    # Compile and return
    return graph.compile()


if __name__ == "__main__":
    """Test graph compilation and visualize structure."""
    from dotenv import load_dotenv
    load_dotenv()

    print("Testing graph compilation...")
    print("="*60)

    # Initialize components
    nodes.initialize_components("openai")

    # Create graph
    graph_app = create_workout_graph()

    print("✓ Graph compiled successfully!")
    print("\nGraph structure:")
    print(f"  Nodes: {len(graph_app.get_graph().nodes)}")
    print(f"  Entry point: extract_intent")
    print(f"  End points: present_single, explain, no_match, error")
    print()

    # Display graph visualization
    print("Generating graph visualization...")
    try:
        if IPYTHON_AVAILABLE:
            display(Image(graph_app.get_graph(xray=1).draw_mermaid_png()))
            print("✓ Graph visualization displayed above")
        else:
            # Save to file instead
            png_data = graph_app.get_graph(xray=1).draw_mermaid_png()
            with open("workout_graph.png", "wb") as f:
                f.write(png_data)
            print("✓ Graph visualization saved to workout_graph.png")
    except Exception as e:
        print(f"Could not generate graph visualization: {e}")
        print("Note: Graph visualization works best in Jupyter notebooks")
