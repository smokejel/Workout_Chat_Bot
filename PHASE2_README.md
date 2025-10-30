# Phase 2: RAG Pipeline - Setup Guide

This guide walks you through setting up and running Phase 2 of the AI Workout Planner project.

## Prerequisites

- Phase 1 completed (documents.pkl exists in data/processed/)
- Python 3.10+
- OpenAI API key in .env (or use local embeddings)

## Step 1: Install Phase 2 Dependencies

```bash
pip install -r requirements.txt
```

New dependencies for Phase 2:
- chromadb==0.5.23
- sentence-transformers==3.3.1
- langchain-openai
- langchain-chroma

## Step 2: Choose Embedding Strategy

You have two options for embeddings:

### Option A: OpenAI Embeddings (Recommended for Quality)
- **Pros**: Better embedding quality, faster
- **Cons**: Requires API key, costs ~$0.02 for 87 documents
- **Setup**: Ensure `OPENAI_API_KEY` is in your `.env` file

### Option B: Local Embeddings (Free)
- **Pros**: No API costs, works offline
- **Cons**: Slower, slightly lower quality
- **Setup**: No API key needed
- **Model**: Uses HuggingFace `all-MiniLM-L6-v2`

To use local embeddings, modify `create_vectorstore.py`:
```python
rag = WorkoutRAG(use_local_embeddings=True)
```

## Step 3: Create Production Vector Store

Run the vector store creation script:

```bash
python create_vectorstore.py
```

Expected output:
```
============================================================
AI Workout Planner - Vector Store Creation
============================================================

[1/3] Loading documents from Phase 1...
  ✓ Loaded 87 documents

[2/3] Initializing RAG pipeline...
  Using OpenAI embeddings (text-embedding-3-small)

[3/3] Creating vector store...
  ✓ Vector store created and persisted to data/processed/chroma_db
  Collection: workout_collection
  Documents: 87

============================================================
Vector Store Statistics
============================================================

Total Documents: 87
Unique Muscle Groups (7): abs, arms, back, chest, full_body, legs, shoulders

Unique Workout Styles (24):
  - Circuit
  - Size Building
  - Strength Phase I
  ...

Testing Retrieval
Query: 'chest workout' | Muscle: chest | Style: None
  1. Monday(Chest) - Strength Phase I
  2. Day 1(Chest) - Size Building
...

✓ Vector Store Creation Complete!
```

This creates:
- `data/processed/chroma_db/` directory with ChromaDB files
- `chroma.sqlite3` database file
- Persisted embeddings for all 87 documents

## Step 4: Run Phase 2 Tests

Run the complete test suite:

```bash
pytest tests/test_phase2_rag.py -v
```

Expected tests (should all pass):
```
tests/test_phase2_rag.py::TestVectorStoreCreation::test_vectorstore_creation PASSED
tests/test_phase2_rag.py::TestVectorStoreCreation::test_vectorstore_creation_empty_documents PASSED
tests/test_phase2_rag.py::TestVectorStoreCreation::test_vectorstore_load PASSED
tests/test_phase2_rag.py::TestVectorStoreCreation::test_vectorstore_load_nonexistent PASSED
tests/test_phase2_rag.py::TestBasicRetrieval::test_basic_retrieval PASSED
tests/test_phase2_rag.py::TestBasicRetrieval::test_retrieval_before_initialization PASSED
tests/test_phase2_rag.py::TestBasicRetrieval::test_get_retriever PASSED
tests/test_phase2_rag.py::TestMetadataFiltering::test_muscle_group_filtering PASSED
tests/test_phase2_rag.py::TestMetadataFiltering::test_muscle_group_filtering_back PASSED
tests/test_phase2_rag.py::TestMetadataFiltering::test_muscle_group_filtering_legs PASSED
tests/test_phase2_rag.py::TestMetadataFiltering::test_workout_style_filtering PASSED
tests/test_phase2_rag.py::TestMetadataFiltering::test_workout_style_filtering_exact PASSED
tests/test_phase2_rag.py::TestMetadataFiltering::test_workout_style_any PASSED
tests/test_phase2_rag.py::TestCombinedFilters::test_combined_filters_chest_strength PASSED
tests/test_phase2_rag.py::TestCombinedFilters::test_combined_filters_back_strength PASSED
tests/test_phase2_rag.py::TestCombinedFilters::test_combined_filters_no_matches PASSED
tests/test_phase2_rag.py::TestRetrievalQuality::test_chest_query_returns_chest PASSED
tests/test_phase2_rag.py::TestRetrievalQuality::test_back_query_returns_back PASSED
tests/test_phase2_rag.py::TestRetrievalQuality::test_leg_query_returns_legs PASSED
tests/test_phase2_rag.py::TestUniqueMetadata::test_get_unique_muscle_groups PASSED
tests/test_phase2_rag.py::TestUniqueMetadata::test_get_unique_workout_styles PASSED
tests/test_phase2_rag.py::TestUniqueMetadata::test_get_unique_metadata_before_init PASSED
```

**Note**: Tests use local embeddings by default to avoid API costs during testing.

## Step 5: Validate Retrieval Quality

Test the RAG pipeline manually:

```python
from src.rag import WorkoutRAG

# Load vector store
rag = WorkoutRAG()
rag.load_vectorstore()

# Test 1: Basic chest query
results = rag.retrieve_with_filters(
    query="chest workout",
    k=3
)

for doc in results:
    print(f"Muscle: {doc.metadata['muscle_group']}")
    print(f"Style: {doc.metadata['workout_style']}")
    print(f"Day: {doc.metadata['day_header']}\n")

# Test 2: Filtered query (back + strength)
results = rag.retrieve_with_filters(
    query="back exercises",
    muscle_group="back",
    workout_style="Strength",
    k=3
)

# Test 3: Get unique values for UI
muscle_groups = rag.get_unique_metadata_values("muscle_group")
print(f"Available muscle groups: {muscle_groups}")
```

## Success Criteria

Phase 2 is complete when:

- ✅ All Phase 2 dependencies installed
- ✅ Vector store created: `data/processed/chroma_db/` exists
- ✅ All 22 tests pass (`pytest tests/test_phase2_rag.py -v`)
- ✅ Muscle group filtering works (returns only matching muscle groups)
- ✅ Workout style filtering works (regex partial matching)
- ✅ Combined filters work (both muscle + style)
- ✅ Vector store can be loaded in new session (persistence verified)
- ✅ Retrieval quality validated (relevant results for test queries)

## Understanding the RAG Pipeline

### Core Components

**WorkoutRAG Class** (`src/rag.py`):
- `create_vectorstore(documents)` - Create embeddings and store in ChromaDB
- `load_vectorstore()` - Load existing vector store from disk
- `get_retriever(search_type, k)` - Get retriever object
- `retrieve_with_filters(query, muscle_group, workout_style, k)` - Main retrieval method
- `get_unique_metadata_values(key)` - Extract unique metadata values

### Metadata Filtering

**Muscle Group** (exact match, lowercase):
```python
results = rag.retrieve_with_filters(
    query="workout",
    muscle_group="chest",  # Exact match
    k=5
)
# Returns only documents with metadata['muscle_group'] == 'chest'
```

**Workout Style** (regex partial match, case-insensitive):
```python
results = rag.retrieve_with_filters(
    query="workout",
    workout_style="Strength",  # Matches "Strength Phase I", "Strength Phase II", etc.
    k=5
)
# Returns documents where 'Strength' appears in metadata['workout_style']
```

**Combined Filters**:
```python
results = rag.retrieve_with_filters(
    query="exercises",
    muscle_group="back",
    workout_style="Strength",
    k=5
)
# Returns only back workouts with "Strength" in the style name
```

### Integration with Phase 3

The `retrieve_with_filters()` method will be called from the LangGraph workflow:

```python
# In src/nodes.py (Phase 3)
def retrieve_workouts(state: WorkoutGraphState) -> WorkoutGraphState:
    muscle = state.get('intent_muscle_group')
    style = state.get('intent_style', 'any')

    query = f"{style} workout for {muscle}"

    results = rag.retrieve_with_filters(
        query=query,
        muscle_group=muscle,
        workout_style=style if style != 'any' else None,
        k=5
    )

    state['retrieved_workouts'] = results
    return state
```

## Troubleshooting

### OpenAI API Key Error
If you get `OPENAI_API_KEY not found`, either:
1. Add key to `.env`: `OPENAI_API_KEY=sk-...`
2. Use local embeddings: `WorkoutRAG(use_local_embeddings=True)`

### Vector Store Not Found
If you get `FileNotFoundError`, run:
```bash
python create_vectorstore.py
```

### Tests Fail with ChromaDB Errors
Make sure ChromaDB is installed:
```bash
pip install chromadb==0.5.23
```

### Slow Embedding Creation
- OpenAI embeddings: ~10-30 seconds for 87 documents
- Local embeddings: ~1-2 minutes for 87 documents

This is normal. The vector store only needs to be created once.

## Next Steps

Once Phase 2 is complete, proceed to:
- **Phase 3:** LangGraph Workflow (stateful conversation graph)
- **Phase 4:** Streamlit UI
- **Phase 5:** Deployment

## File Structure

After Phase 2 completion:

```
Workout_Chat_Bot/
├── src/
│   ├── preprocessing.py          # Phase 1
│   └── rag.py                    # Phase 2 ✓
├── data/
│   └── processed/
│       ├── documents.pkl         # Phase 1 output
│       └── chroma_db/            # Phase 2 output ✓
│           └── chroma.sqlite3
├── tests/
│   ├── test_phase1_preprocessing.py
│   └── test_phase2_rag.py        # Phase 2 tests ✓
├── create_vectorstore.py         # Helper script ✓
├── requirements.txt              # Updated with Phase 2 deps ✓
└── PHASE2_README.md             # This file
```
