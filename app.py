"""Streamlit UI for AI Workout Planner.

This is the main entry point for the web application. It provides a chat
interface for users to interact with the workout recommendation system.

Features:
    - Chat-based interaction
    - Rate limiting (5 req/hour, 20 req/day)
    - Cost monitoring ($5/day budget)
    - Analytics tracking
    - Session state management
"""

import streamlit as st
from dotenv import load_dotenv

from src.models import create_initial_state
from src.graph import create_workout_graph
from src import nodes
from src.utils import rate_limiter, cost_monitor, analytics


# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="AI Workout Planner",
    page_icon="💪",
    layout="centered",
    initial_sidebar_state="auto",
)


def get_session_info() -> dict:
    """Get session information for fingerprinting.

    Returns:
        Dictionary with session data for fingerprinting
    """
    # Use Streamlit's session ID and some browser info
    session_id = st.runtime.scriptrunner.add_script_run_ctx().streamlit_script_run_ctx.session_id

    # Note: In production, you might include more browser fingerprint data
    # For now, we use the session ID which is unique per browser session
    return {"session_id": session_id}


def initialize_session_state():
    """Initialize Streamlit session state."""
    if "initialized" not in st.session_state:
        # Initialize components
        nodes.initialize_components(model_provider="openai")
        st.session_state.graph = create_workout_graph()

        # Initialize graph state
        st.session_state.graph_state = create_initial_state()

        # Initialize fingerprint
        session_info = get_session_info()
        limiter = rate_limiter.get_default_limiter()
        st.session_state.fingerprint = limiter.get_fingerprint(session_info)

        # Log session start
        analytics.log_session_start(st.session_state.fingerprint)

        # Mark as initialized
        st.session_state.initialized = True


def display_sidebar():
    """Display sidebar with usage statistics and information."""
    with st.sidebar:
        st.title("ℹ️ Information")

        # Rate limit status
        st.subheader("Rate Limits")
        usage_stats = rate_limiter.get_usage_stats(get_session_info())

        st.metric(
            "Hourly Requests",
            f"{usage_stats['hourly_count']}/{usage_stats['hourly_limit']}",
            delta=f"{usage_stats['hourly_remaining']} remaining",
            delta_color="normal",
        )

        st.metric(
            "Daily Requests",
            f"{usage_stats['daily_count']}/{usage_stats['daily_limit']}",
            delta=f"{usage_stats['daily_remaining']} remaining",
            delta_color="normal",
        )

        # Budget status
        st.subheader("Daily Budget")
        budget_stats = cost_monitor.get_daily_stats()

        st.metric(
            "Spent Today",
            f"${budget_stats['total_cost']:.4f}",
            delta=f"${budget_stats['remaining_budget']:.4f} remaining",
            delta_color="inverse",
        )

        st.progress(
            min(1.0, budget_stats['total_cost'] / budget_stats['daily_budget']),
            text=f"${budget_stats['daily_budget']:.2f} daily limit",
        )

        # Information
        st.subheader("About")
        st.markdown(
            """
            **AI Workout Planner** helps you find personalized workout routines
            based on your goals, time availability, and preferred workout style.

            **How to use:**
            1. Describe your workout goals (e.g., "I want to work on my legs")
            2. Provide your available time (in minutes)
            3. Choose a workout style (strength, size, circuit, etc.)
            4. Get personalized workout recommendations!

            **Available muscle groups:**
            - Legs
            - Chest
            - Back
            - Arms
            - Shoulders
            - Abs
            - Full Body

            **Note:** If no exact matches are found, try using "any" for the
            workout style (e.g., "chest workout, any style, 45 minutes").
            """
        )

        st.divider()
        st.caption("Powered by OpenAI & LangGraph")


def display_chat_message(role: str, content: str):
    """Display a chat message.

    Args:
        role: Message role ("user" or "assistant")
        content: Message content
    """
    if role == "user":
        with st.chat_message("user"):
            st.markdown(content)
    else:
        with st.chat_message("assistant", avatar="💪"):
            st.markdown(content)


def process_user_input(user_input: str):
    """Process user input through the graph.

    Args:
        user_input: User's message
    """
    # Add user message to graph state
    st.session_state.graph_state["conversation_history"].append(("user", user_input))

    # Check rate limit
    allowed, message, fingerprint = rate_limiter.check_rate_limit(get_session_info())

    if not allowed:
        # Rate limit exceeded
        analytics.log_rate_limit_hit(
            fingerprint,
            "hourly" if "Hourly" in message else "daily",
        )

        # Display error message
        st.session_state.graph_state["conversation_history"].append(
            ("assistant", f"⚠️ {message}")
        )
        return

    # Check budget
    budget_allowed, budget_message, remaining = cost_monitor.check_budget()

    if not budget_allowed:
        # Budget exceeded
        stats = cost_monitor.get_daily_stats()
        analytics.log_budget_exceeded(stats["total_cost"], stats["daily_budget"])

        # Display error message
        st.session_state.graph_state["conversation_history"].append(
            ("assistant", f"⚠️ {budget_message}")
        )
        return

    # Process through graph
    try:
        with st.spinner("Thinking..."):
            result = st.session_state.graph.invoke(st.session_state.graph_state)
            st.session_state.graph_state = result

            # Record request
            rate_limiter.record_request(fingerprint)

            # Estimate and record cost (we'll use actual tokens if available)
            # For now, use estimated cost
            estimated_cost = cost_monitor.estimate_request_cost()
            cost_monitor.record_usage(
                "gpt-4o-mini",
                input_tokens=1500,
                output_tokens=500,
                metadata={
                    "step": result.get("current_step"),
                    "muscle_group": result.get("intent_muscle_group"),
                },
            )

            # Log analytics for successful workout generation
            if result.get("current_step") in ["present_single", "present_multiple"]:
                analytics.log_workout_generated(
                    fingerprint,
                    result.get("intent_muscle_group", "unknown"),
                    result.get("intent_style", "unknown"),
                    result.get("intent_time_available", 0),
                    result.get("retrieved_workouts", [{}])[0]
                    .get("metadata", {})
                    .get("workout_style", "unknown"),
                )
            elif result.get("current_step") == "no_match":
                analytics.log_no_match(
                    fingerprint,
                    result.get("intent_muscle_group", "unknown"),
                    result.get("intent_style", "unknown"),
                    result.get("intent_time_available", 0),
                )

    except Exception as e:
        # Log error
        analytics.log_error("graph_error", str(e), fingerprint)

        # Display error message
        error_message = "❌ An error occurred while processing your request. Please try again."
        st.session_state.graph_state["conversation_history"].append(
            ("assistant", error_message)
        )


def main():
    """Main application entry point."""
    # Initialize session state
    initialize_session_state()

    # Display sidebar
    display_sidebar()

    # Main chat interface
    st.title("💪 AI Workout Planner")
    st.markdown("Get personalized workout recommendations tailored to your goals!")

    # Display initial greeting if no conversation history
    if len(st.session_state.graph_state["conversation_history"]) == 0:
        greeting = (
            "👋 **Welcome to the AI Workout Planner!**\n\n"
            "I can help you find the perfect workout based on your goals, "
            "available time, and preferred workout style.\n\n"
            "**To get started, tell me:**\n"
            "- What muscle group you want to target (e.g., legs, chest, back)\n"
            "- How much time you have (in minutes)\n"
            "- What style of workout you prefer (e.g., strength, size, circuit)\n\n"
            "**Example:** *\"I want to develop my legs. I have about 45 minutes. "
            "Circuit training is good.\"*\n\n"
            "Or just start with one piece of information, and I'll ask you "
            "for the rest!"
        )

        st.session_state.graph_state["conversation_history"].append(
            ("assistant", greeting)
        )

    # Display conversation history
    for role, content in st.session_state.graph_state["conversation_history"]:
        display_chat_message(role, content)

    # Chat input
    user_input = st.chat_input("Tell me about your workout goals...")

    if user_input:
        # Display user message immediately
        display_chat_message("user", user_input)

        # Process input
        process_user_input(user_input)

        # Rerun to display assistant response
        st.rerun()


if __name__ == "__main__":
    main()
