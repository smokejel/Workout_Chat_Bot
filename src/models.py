"""State definitions and Pydantic models for LangGraph workflow."""
from typing import TypedDict, List, Optional, Tuple, Literal
from pydantic import BaseModel, Field
from langchain_core.documents import Document


class WorkoutGraphState(TypedDict, total=False):
    """State for the workout recommendation graph.

    This state is passed between nodes and tracks the entire conversation context.
    """
    # Conversation tracking
    conversation_history: List[Tuple[str, str]]  # [(role, message), ...]
    current_step: str

    # User intent extraction
    intent_muscle_group: Optional[str]
    intent_time_available: Optional[int]  # minutes
    intent_style: Optional[str]
    intent_confidence: Optional[float]  # 0.0 to 1.0

    # Retrieval results
    retrieved_workouts: List[Document]
    selected_workout_index: Optional[int]
    final_workout: Optional[str]

    # Question handling
    user_question_type: Optional[Literal["clarification", "why", "modify", "general"]]
    explanation_context: Optional[str]

    # Error handling
    error_message: Optional[str]


class WorkoutIntent(BaseModel):
    """Structured representation of user's workout intent.

    This is used with PydanticOutputParser for LLM-based intent extraction.
    """
    muscle_group: Optional[str] = Field(
        default=None,
        description="Target muscle group (chest, back, legs, shoulders, arms, abs, full_body)"
    )
    time_available: Optional[int] = Field(
        default=None,
        description="Time available for workout in minutes"
    )
    workout_style: Optional[str] = Field(
        default=None,
        description="Preferred workout style (strength, size, circuit, platinum, physique, split)"
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence in the extracted intent (0.0 to 1.0)"
    )
    question_type: Literal["clarification", "why", "modify", "general"] = Field(
        default="general",
        description="Type of user question: clarification (needs more info), why (explanation request), modify (change workout), general (other)"
    )


def create_initial_state() -> WorkoutGraphState:
    """Create initial state for a new conversation.

    Returns:
        Fresh WorkoutGraphState with default values
    """
    return WorkoutGraphState(
        conversation_history=[],
        current_step="start",
        intent_muscle_group=None,
        intent_time_available=None,
        intent_style=None,
        intent_confidence=None,
        retrieved_workouts=[],
        selected_workout_index=None,
        final_workout=None,
        user_question_type=None,
        explanation_context=None,
        error_message=None,
    )
