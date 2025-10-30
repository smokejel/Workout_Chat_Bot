"""Graph nodes for the workout recommendation conversational workflow."""
import re
from typing import Optional
from langchain.output_parsers import PydanticOutputParser
from src.models import WorkoutGraphState, WorkoutIntent

# Global variables for LLM and RAG
# Must call initialize_components() before using any nodes
llm = None
rag = None


def initialize_components(model_provider: str = "openai"):
    """Initialize LLM and RAG components.

    Must be called before using any graph nodes.

    Args:
        model_provider: LLM provider ("openai", "anthropic", "google")
    """
    global llm, rag

    from src.utils.llm_factory import create_llm
    from src.rag import WorkoutRAG

    print(f"Initializing components with {model_provider} LLM...")

    llm = create_llm(model_provider)
    rag = WorkoutRAG()
    rag.load_vectorstore()

    print("✓ Components initialized successfully")


# ============================================================================
# Helper Functions
# ============================================================================

def parse_selection(text: str) -> Optional[int]:
    """Parse user's workout selection from various formats.

    Examples:
        "1" → 0
        "2" → 1
        "option 2" → 1
        "the first one" → 0
        "second" → 1

    Args:
        text: User input text

    Returns:
        Index (0, 1, or 2) or None if invalid
    """
    text_lower = text.lower().strip()

    # Direct number
    if text_lower in ["1", "one", "first", "1st"]:
        return 0
    elif text_lower in ["2", "two", "second", "2nd"]:
        return 1
    elif text_lower in ["3", "three", "third", "3rd"]:
        return 2

    # "option X" or "workout X"
    match = re.search(r"(?:option|workout|number)\s*(\d)", text_lower)
    if match:
        num = int(match.group(1))
        if 1 <= num <= 3:
            return num - 1

    # Just a digit
    match = re.search(r"\b([123])\b", text)
    if match:
        return int(match.group(1)) - 1

    return None


# ============================================================================
# Graph Nodes
# ============================================================================

def greet_user(state: WorkoutGraphState) -> WorkoutGraphState:
    """Initial greeting node.

    Args:
        state: Current graph state

    Returns:
        Updated state with greeting added to conversation history
    """
    greeting = (
        "👋 Welcome to the AI Workout Planner!\n\n"
        "I can help you find the perfect workout based on your goals. "
        "Tell me:\n"
        "• Which muscle group do you want to train? (chest, back, legs, etc.)\n"
        "• How much time do you have?\n"
        "• What style of workout? (strength, size building, circuit, etc.)\n\n"
        "What are you looking for today?"
    )

    state["conversation_history"].append(("assistant", greeting))
    state["current_step"] = "greeting_complete"

    return state


def extract_intent(state: WorkoutGraphState) -> WorkoutGraphState:
    """Extract user intent from their message using LLM.

    Args:
        state: Current graph state

    Returns:
        Updated state with extracted intent fields
    """
    # Get last user message
    if not state["conversation_history"]:
        state["error_message"] = "No user message found"
        return state

    user_message = None
    for role, message in reversed(state["conversation_history"]):
        if role == "user":
            user_message = message
            break

    if not user_message:
        state["error_message"] = "No user message found"
        return state

    try:
        # Setup parser
        parser = PydanticOutputParser(pydantic_object=WorkoutIntent)

        # Build prompt with context
        existing_muscle = state.get("intent_muscle_group") or "not specified"
        existing_time = state.get("intent_time_available") or "not specified"
        existing_style = state.get("intent_style") or "not specified"

        prompt = f"""Extract workout preferences from the user's message.

User message: "{user_message}"

Context from previous conversation:
- Muscle group: {existing_muscle}
- Time available: {existing_time} minutes
- Workout style: {existing_style}

Extract and return structured intent with confidence score (0.0 to 1.0).
For question_type, determine if this is:
- "clarification": User is providing info / needs more info
- "why": User is asking for explanations about exercises
- "modify": User wants to change their workout
- "general": Other questions

{parser.get_format_instructions()}
"""

        # Call LLM
        result = llm.invoke(prompt)
        intent = parser.parse(result.content)

        # Update state with extracted intent
        if intent.muscle_group:
            state["intent_muscle_group"] = intent.muscle_group.lower()
        if intent.time_available:
            state["intent_time_available"] = intent.time_available
        if intent.workout_style:
            state["intent_style"] = intent.workout_style
        if intent.confidence is not None:
            state["intent_confidence"] = intent.confidence
        state["user_question_type"] = intent.question_type

        state["current_step"] = "intent_extracted"

    except Exception as e:
        state["error_message"] = f"Intent extraction failed: {str(e)}"

    return state


def ask_missing_info(state: WorkoutGraphState) -> WorkoutGraphState:
    """Ask for missing required information.

    Priority: muscle group → time → style

    Args:
        state: Current graph state

    Returns:
        Updated state with question added to conversation
    """
    # Check what's missing (priority order)
    if not state.get("intent_muscle_group"):
        question = (
            "Which muscle group would you like to train? "
            "For example: chest, back, legs, shoulders, arms, or full body."
        )
    elif not state.get("intent_time_available"):
        muscle = state["intent_muscle_group"]
        question = (
            f"Great! How much time do you have for your {muscle} workout? "
            "(in minutes)"
        )
    elif not state.get("intent_style"):
        muscle = state["intent_muscle_group"]
        question = (
            f"Perfect! What style of {muscle} workout are you looking for?\n"
            "• Strength training (heavy weights, low reps)\n"
            "• Size building (muscle growth, moderate reps)\n"
            "• Circuit training (fast-paced, conditioning)\n"
            "• Or just say 'any' for a recommendation"
        )
    else:
        # All info collected (shouldn't reach here, but just in case)
        question = "I have all your info! Let me find a workout for you."

    state["conversation_history"].append(("assistant", question))
    state["current_step"] = "gathering_info"

    return state


def retrieve_workouts(state: WorkoutGraphState) -> WorkoutGraphState:
    """Retrieve workouts from RAG system based on user intent.

    Args:
        state: Current graph state

    Returns:
        Updated state with retrieved workouts
    """
    try:
        muscle = state.get("intent_muscle_group")
        style = state.get("intent_style", "any")

        # Build query
        if style and style != "any":
            query = f"{style} workout for {muscle}"
        else:
            query = f"workout for {muscle}"

        # Call RAG
        results = rag.retrieve_with_filters(
            query=query,
            muscle_group=muscle,
            workout_style=style if style != "any" else None,
            k=5
        )

        state["retrieved_workouts"] = results
        state["current_step"] = "retrieval_complete"

    except Exception as e:
        state["error_message"] = f"Retrieval failed: {str(e)}"

    return state


def present_single_workout(state: WorkoutGraphState) -> WorkoutGraphState:
    """Present a single workout to the user.

    Args:
        state: Current graph state

    Returns:
        Updated state with workout presentation
    """
    # Get workout (either selected or first one)
    idx = state.get("selected_workout_index")
    if idx is None:
        idx = 0
    workouts = state.get("retrieved_workouts", [])

    if not workouts or idx >= len(workouts):
        state["error_message"] = "No workout to present"
        return state

    workout = workouts[idx]

    # Format presentation
    metadata = workout.metadata
    response = f"""🎯 Here's your workout:

**{metadata['day_header']}**
Style: {metadata['workout_style']}
Focus: {metadata['muscle_group'].title()}
Exercises: {metadata['num_exercises']}

{workout.page_content}

---
💬 You can ask me:
• "Why this exercise?" for explanations
• "Show me something different" for alternatives
"""

    state["conversation_history"].append(("assistant", response))
    state["final_workout"] = workout.page_content
    state["current_step"] = "workout_presented"

    return state


def present_multiple_options(state: WorkoutGraphState) -> WorkoutGraphState:
    """Present multiple workout options for user selection.

    Args:
        state: Current graph state

    Returns:
        Updated state with options presented
    """
    workouts = state.get("retrieved_workouts", [])

    if not workouts:
        state["error_message"] = "No workouts to present"
        return state

    # Show top 3
    options_text = "I found several workouts for you! Here are your top options:\n\n"

    for i, workout in enumerate(workouts[:3], 1):
        metadata = workout.metadata
        options_text += (
            f"**Option {i}: {metadata['day_header']}**\n"
            f"  Style: {metadata['workout_style']}\n"
            f"  Exercises: {metadata['num_exercises']}\n"
            f"  Focus: {metadata['muscle_group'].title()}\n\n"
        )

    options_text += "\nWhich would you like? (Reply with 1, 2, or 3)"

    state["conversation_history"].append(("assistant", options_text))
    state["current_step"] = "awaiting_selection"

    return state


def select_workout_option(state: WorkoutGraphState) -> WorkoutGraphState:
    """Process user's workout selection.

    Args:
        state: Current graph state

    Returns:
        Updated state with selected index
    """
    # Get last user message
    user_message = None
    for role, message in reversed(state["conversation_history"]):
        if role == "user":
            user_message = message
            break

    if not user_message:
        state["error_message"] = "No selection provided"
        return state

    # Parse selection
    selection = parse_selection(user_message)

    if selection is None:
        # Invalid selection - ask again
        error_msg = (
            "I didn't catch that. Please reply with 1, 2, or 3 to select your workout."
        )
        state["conversation_history"].append(("assistant", error_msg))
        state["current_step"] = "awaiting_selection"  # Stay in same state
        return state

    # Valid selection
    state["selected_workout_index"] = selection
    state["current_step"] = "selection_made"

    return state


def explain_exercise(state: WorkoutGraphState) -> WorkoutGraphState:
    """Explain why exercises in the workout are effective.

    Args:
        state: Current graph state

    Returns:
        Updated state with explanation
    """
    # Get workout context
    workout_info = state.get("final_workout")
    if not workout_info and state.get("retrieved_workouts"):
        workout_info = state["retrieved_workouts"][0].page_content

    if not workout_info:
        state["error_message"] = "No workout to explain"
        return state

    # Get user's question
    user_message = ""
    for role, message in reversed(state["conversation_history"]):
        if role == "user":
            user_message = message
            break

    try:
        # Build prompt
        prompt = f"""The user asked: "{user_message}"

Here's their workout:
{workout_info}

Provide a brief, encouraging explanation (2-3 sentences) about:
- Why these exercises are effective for their goal
- What muscles they target
- How they fit together in the workout plan

Be positive, educational, and motivational."""

        # Call LLM
        explanation = llm.invoke(prompt).content

        response = f"💡 {explanation}"
        state["conversation_history"].append(("assistant", response))
        state["current_step"] = "explanation_given"

    except Exception as e:
        state["error_message"] = f"Explanation failed: {str(e)}"

    return state


def handle_no_match(state: WorkoutGraphState) -> WorkoutGraphState:
    """Handle case when no workouts match the criteria.

    Args:
        state: Current graph state

    Returns:
        Updated state with helpful message
    """
    muscle = state.get("intent_muscle_group", "that muscle group")
    style = state.get("intent_style", "that style")

    message = f"""😕 I couldn't find any workouts matching:
- Muscle: {muscle}
- Style: {style}

Here's what you can try:
• Try a different muscle group
• Change the workout style (strength, size, circuit, or 'any')
• Ask me to show all {muscle} workouts

What would you like to do?"""

    state["conversation_history"].append(("assistant", message))
    state["current_step"] = "no_match"

    return state


def handle_error(state: WorkoutGraphState) -> WorkoutGraphState:
    """Handle errors gracefully.

    Args:
        state: Current graph state

    Returns:
        Updated state with error recovery message
    """
    error = state.get("error_message", "Unknown error occurred")

    message = f"""⚠️ Oops! Something went wrong:
{error}

Let's start over. What kind of workout are you looking for today?"""

    state["conversation_history"].append(("assistant", message))
    state["current_step"] = "error_handled"

    # Clear error for next attempt
    state["error_message"] = None

    return state


# ============================================================================
# Router Functions
# ============================================================================

def should_ask_more_info(state: WorkoutGraphState) -> str:
    """Route based on whether we have all required info.

    Args:
        state: Current graph state

    Returns:
        Next node name ("ask_missing_info" or "retrieve_workouts")
    """
    # Check if we have all required info
    if not state.get("intent_muscle_group"):
        return "ask_missing_info"
    if not state.get("intent_time_available"):
        return "ask_missing_info"
    if not state.get("intent_style"):
        return "ask_missing_info"

    # All info collected
    return "retrieve_workouts"


def route_after_retrieval(state: WorkoutGraphState) -> str:
    """Route after retrieval based on results and user question type.

    Args:
        state: Current graph state

    Returns:
        Next node name
    """
    # Priority 1: Check for errors
    if state.get("error_message"):
        return "handle_error"

    # Priority 2: Check if no results
    retrieved = state.get("retrieved_workouts", [])
    if not retrieved or len(retrieved) == 0:
        return "handle_no_match"

    # Priority 3: Check if user asking "why"
    if state.get("user_question_type") == "why":
        return "explain_exercise"

    # Priority 4: Single result - present directly
    if len(retrieved) == 1:
        return "present_single_workout"

    # Priority 5: Multiple results - show options
    return "present_multiple_options"
