# Phase 3: LangGraph Workflow - Current Status

## ✅ Completed So Far (Session 1)

### 1. Dependencies Updated
- ✅ Added `langgraph==0.2.50` to requirements.txt
- ✅ Added `langchain-anthropic` (optional)
- ✅ Added `langchain-google-genai` (optional)

**Next step:** Install dependencies
```bash
pip install -r requirements.txt
```

### 2. State Models Created (`src/models.py`)
- ✅ `WorkoutGraphState` (TypedDict) - Complete state definition with all fields
- ✅ `WorkoutIntent` (Pydantic BaseModel) - For LLM-based intent extraction
- ✅ `create_initial_state()` - Helper to create fresh state

**Fields in WorkoutGraphState:**
- Conversation: `conversation_history`, `current_step`
- Intent: `intent_muscle_group`, `intent_time_available`, `intent_style`, `intent_confidence`
- Results: `retrieved_workouts`, `selected_workout_index`, `final_workout`
- Questions: `user_question_type`, `explanation_context`
- Errors: `error_message`

### 3. LLM Factory Created (`src/utils/llm_factory.py`)
- ✅ Multi-provider support (OpenAI, Anthropic, Google)
- ✅ Configurable temperature and max_tokens
- ✅ API key validation
- ✅ Test script included

**Usage:**
```python
from src.utils.llm_factory import create_llm

llm = create_llm("openai")  # Uses gpt-4o-mini by default
llm = create_llm("anthropic")  # Uses claude-3-5-sonnet
llm = create_llm("google")  # Uses gemini-1.5-flash
```

---

## 🚧 Remaining Work (Session 2)

### 4. Graph Nodes (`src/nodes.py`) - **CRITICAL, LARGEST FILE**

**Module-level components:**
```python
# Global variables
llm = None
rag = None

def initialize_components(model_provider="openai"):
    """Initialize LLM and RAG before using nodes."""
    global llm, rag
    llm = create_llm(model_provider)
    rag = WorkoutRAG()
    rag.load_vectorstore()
```

**Helper functions:**
```python
def parse_selection(text: str) -> Optional[int]:
    """Parse workout selection from user input.

    Examples:
        "1" → 0
        "option 2" → 1
        "the first one" → 0
    """
    # Implementation: regex + keyword matching
```

**10 Nodes to implement:**

1. **`greet_user(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Add welcome message to conversation_history
   # Set current_step = "greeting_complete"
   # Return updated state
   ```

2. **`extract_intent(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Get last user message from conversation_history
   # Use LLM with PydanticOutputParser to extract WorkoutIntent
   # Update: intent_muscle_group, intent_time_available, intent_style
   # Update: intent_confidence, user_question_type
   # Set current_step = "intent_extracted"
   # Return updated state
   ```

   **LLM Prompt Template:**
   ```python
   from langchain.output_parsers import PydanticOutputParser

   parser = PydanticOutputParser(pydantic_object=WorkoutIntent)

   prompt = f"""
   Extract workout preferences from the user's message.

   User message: "{user_message}"

   Previous context:
   - Muscle group: {state.get('intent_muscle_group', 'not specified')}
   - Time: {state.get('intent_time_available', 'not specified')} minutes
   - Style: {state.get('intent_style', 'not specified')}

   {parser.get_format_instructions()}
   """
   ```

3. **`ask_missing_info(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Check what's missing (priority: muscle → time → style)
   # Generate contextual question
   # Add question to conversation_history
   # Set current_step = "gathering_info"
   # Return updated state
   ```

4. **`retrieve_workouts(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Build query from muscle + style
   # Call: rag.retrieve_with_filters(query, muscle_group, workout_style, k=5)
   # Set retrieved_workouts
   # Set current_step = "retrieval_complete"
   # Return updated state
   ```

5. **`present_single_workout(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Get workout from retrieved_workouts[selected_workout_index or 0]
   # Format with metadata + page_content (markdown table)
   # Add to conversation_history
   # Set final_workout
   # Set current_step = "workout_presented"
   # Return updated state
   ```

6. **`present_multiple_options(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Show top 3 from retrieved_workouts
   # Format as numbered list with summaries
   # Add to conversation_history
   # Set current_step = "awaiting_selection"
   # Return updated state
   ```

7. **`select_workout_option(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Parse selection using parse_selection()
   # Validate index (0-2)
   # Set selected_workout_index
   # Set current_step = "selection_made"
   # Return updated state
   ```

8. **`explain_exercise(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Use LLM to explain exercises
   # Context from final_workout
   # Add explanation to conversation_history (2-3 sentences)
   # Set current_step = "explanation_given"
   # Return updated state
   ```

9. **`handle_no_match(state: WorkoutGraphState) -> WorkoutGraphState`**
   ```python
   # Suggest alternatives
   # Add helpful message to conversation_history
   # Set current_step = "no_match"
   # Return updated state
   ```

10. **`handle_error(state: WorkoutGraphState) -> WorkoutGraphState`**
    ```python
    # Display error_message from state
    # Add recovery message to conversation_history
    # Set current_step = "error_handled"
    # Return updated state
    ```

**2 Router functions:**

1. **`should_ask_more_info(state: WorkoutGraphState) -> str`**
   ```python
   # Return "ask_missing_info" if missing muscle/time/style
   # Return "retrieve_workouts" if complete
   ```

2. **`route_after_retrieval(state: WorkoutGraphState) -> str`**
   ```python
   # Priority checks:
   # 1. If error_message → "handle_error"
   # 2. If no retrieved_workouts → "handle_no_match"
   # 3. If user_question_type == "why" → "explain_exercise"
   # 4. If len(retrieved_workouts) == 1 → "present_single_workout"
   # 5. If len(retrieved_workouts) > 1 → "present_multiple_options"
   ```

---

### 5. Graph Construction (`src/graph.py`)

```python
from langgraph.graph import StateGraph, END
from src.models import WorkoutGraphState
from src import nodes

def create_workout_graph():
    """Create and compile the workout recommendation graph."""

    # Create graph
    graph = StateGraph(WorkoutGraphState)

    # Add all nodes
    graph.add_node("greet", nodes.greet_user)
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
    graph.set_entry_point("greet")

    # Add edges
    graph.add_edge("greet", "extract_intent")
    graph.add_conditional_edges(
        "extract_intent",
        nodes.should_ask_more_info,
        {
            "ask_missing_info": "ask_info",
            "retrieve_workouts": "retrieve"
        }
    )
    graph.add_edge("ask_info", "extract_intent")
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
    graph.add_edge("present_options", "select_option")
    graph.add_edge("select_option", "present_single")
    graph.add_edge("present_single", END)
    graph.add_edge("explain", END)
    graph.add_edge("no_match", END)
    graph.add_edge("error", END)

    # Compile and return
    return graph.compile()
```

---

### 6. Tests (`tests/test_phase3_graph.py`)

**Test structure:**
- Fixtures for mocking LLM/RAG
- Unit tests for each node
- Router tests
- Integration tests for full workflows

**Key tests needed:**
- `test_greet_user`
- `test_extract_intent_complete`
- `test_extract_intent_partial`
- `test_ask_missing_info`
- `test_retrieve_workouts`
- `test_present_single_workout`
- `test_present_multiple_options`
- `test_select_workout_option`
- `test_explain_exercise`
- `test_handle_no_match`
- `test_should_ask_more_info_router`
- `test_route_after_retrieval_router`
- `test_complete_workflow_single_result`
- `test_workflow_with_selection`

---

### 7. Demo Script (`demo_graph.py`)

```python
from dotenv import load_dotenv
from src.models import create_initial_state
from src.graph import create_workout_graph
from src import nodes

load_dotenv()

# Initialize
nodes.initialize_components(model_provider="openai")
graph_app = create_workout_graph()

# Create initial state
state = create_initial_state()

print("AI Workout Planner - Interactive Demo")
print("="*60)
print("Type 'quit' to exit\n")

# Conversation loop
while True:
    user_input = input("You: ")

    if user_input.lower() == 'quit':
        break

    # Add user message to state
    state['conversation_history'].append(("user", user_input))

    # Invoke graph
    result = graph_app.invoke(state)
    state = result

    # Get last assistant message
    for role, message in reversed(state['conversation_history']):
        if role == "assistant":
            print(f"\nAssistant: {message}\n")
            break
```

---

## Next Session Checklist

Before starting implementation:

1. **Install Phase 3 dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Verify Phase 2 works:**
   ```bash
   python Test_RAG.py
   ```
   Should return documents with `workout_style_category` field.

3. **Test LLM factory:**
   ```bash
   python src/utils/llm_factory.py
   ```

4. **Review models:**
   ```bash
   python -c "from src.models import create_initial_state; print(create_initial_state())"
   ```

## Implementation Order (Recommended)

1. Start with `src/nodes.py`:
   - Implement helper functions first
   - Implement nodes 1-3 (greet, extract_intent, ask_info)
   - Test manually with simple state
   - Add remaining nodes

2. Build `src/graph.py`:
   - Add nodes to graph
   - Add edges
   - Compile and test

3. Create `demo_graph.py`:
   - Test interactive conversation
   - Debug any issues

4. Write `tests/test_phase3_graph.py`:
   - Start with unit tests
   - Add integration tests

## Estimated Time: 6-10 hours

- `src/nodes.py`: 4-6 hours
- `src/graph.py`: 1 hour
- `demo_graph.py`: 30 minutes
- `tests/test_phase3_graph.py`: 2-3 hours
- Debugging: 1-2 hours

---

## Key Notes

- **State immutability:** Always return new/updated state dict, don't mutate
- **Conversation history:** Append as tuples `("user"/"assistant", message)`
- **Error handling:** Wrap LLM/RAG calls in try/except, set error_message
- **RAG integration:** Remember to call `initialize_components()` before using graph
- **Testing:** Mock LLM/RAG for unit tests, use real components for integration

Good luck with Phase 3 implementation! 🚀
