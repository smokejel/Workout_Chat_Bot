# AI Workout Planner - LangGraph Human-in-the-Loop Project Specification

## Project Overview

**Name:** AI Workout Planner - Intelligent Conversational Agent

**Purpose:** Build a stateful, conversational AI agent using LangGraph that recommends personalized workout plans through Retrieval-Augmented Generation (RAG) over ~24 personal workout CSV files. The application showcases human-in-the-loop AI interactions where users can ask clarifying questions, understand recommendations, and iteratively refine their workout plans.

**Target Audience:**
- **Demo Users:** Non-technical fitness enthusiasts visiting mikescorner.io
- **GitHub Users:** Developers interested in LangGraph, RAG, and agentic workflows

**Key Features:**
- Natural conversational interface for workout planning
- Context-aware recommendations based on muscle group, time, and style preferences
- Human-in-the-loop interactions: clarifications, explanations ("why this exercise?")
- Multi-LLM support (OpenAI, Claude, Gemini)
- Rate-limited demo deployment with cost controls
- Full local deployment option for unlimited usage

---

## Technical Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface (Streamlit)                │
│  - Chat Interface  - Sidebar (Model Selection, Metrics)      │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ↓
┌─────────────────────────────────────────────────────────────┐
│               LangGraph Orchestration Layer                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  State Management (WorkoutGraphState)                │   │
│  │  - Conversation history                              │   │
│  │  - User intents (muscle, time, style)               │   │
│  │  - Retrieved workouts                                │   │
│  │  - Current workflow step                             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │
│  │  Greet   │→│ Extract  │→│Retrieval │→│ Present  │     │
│  │  Node    │ │  Intent  │ │  Node    │ │  Node    │     │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘     │
│       ↓             ↓            ↓            ↓            │
│  ┌──────────────────────────────────────────────────┐     │
│  │      Conditional Routing Logic                    │     │
│  │  - No matches → Handle no match                  │     │
│  │  - Single match → Present plan                   │     │
│  │  - Multiple → Present options                    │     │
│  │  - "Why?" question → Explain node                │     │
│  └──────────────────────────────────────────────────┘     │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                    RAG Pipeline Layer                        │
│  ┌────────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │  Embeddings    │→ │  ChromaDB    │→ │   Retriever   │  │
│  │  (OpenAI/etc)  │  │ Vector Store │  │ (w/ filters)  │  │
│  └────────────────┘  └──────────────┘  └───────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                   Data Layer (Documents)                     │
│  24 Workout CSV Files → Processed Documents with Metadata    │
│  - workout_style, muscle_group, source_file, day_header     │
└─────────────────────────────────────────────────────────────┘
```

### Conversation Flow Example

```
User: "I want to train chest"
  ↓
[Extract Intent Node] → muscle_group: "chest"
  ↓
[Ask Time Node] → "How much time do you have?"
  ↓
User: "45 minutes"
  ↓
[Extract Intent Node] → time: 45
  ↓
[Ask Style Node] → "What style? (Strength, Size Building, Circuit, or any)"
  ↓
User: "strength"
  ↓
[Retrieval Node] → Query ChromaDB with filters
  ↓
[Conditional Router]
  ├─ No matches → "Sorry, no match found"
  ├─ 1 match → Present workout plan
  └─ Multiple matches → "I found 3 options. Which looks best?"
      ↓
      User selects option 2
      ↓
      [Select Option Node] → Present selected workout
      ↓
      User: "Why did you recommend incline bench press?"
      ↓
      [Explain Exercise Node] → Generate explanation using LLM + context
```

---

## Tech Stack

### Core Dependencies

```
# LLM & Orchestration
langgraph==0.2.50
langchain==0.3.12
langchain-openai==0.2.14
langchain-anthropic==0.3.8
langchain-google-genai==2.0.8
langchain-community==0.3.12

# Vector Store & Embeddings
chromadb==0.5.23
sentence-transformers==3.3.1  # For local embeddings option

# Data Processing
pandas==2.2.3
openpyxl==3.1.5  # For Excel file handling

# Web Interface
streamlit==1.41.1

# Rate Limiting & Monitoring
redis==5.2.1  # Optional: for production rate limiting
python-dotenv==1.0.1

# Analytics
pydantic==2.10.4
```

### Development Tools

```
pytest==8.3.4
black==24.10.0
ruff==0.8.4
```

---

## Repository Structure

```
workout-ai-planner/
├── app.py                        # Main Streamlit application
├── src/
│   ├── __init__.py
│   ├── preprocessing.py          # Phase 1: ETL (CSV → Documents)
│   ├── rag.py                    # Phase 2: Vector store & retriever
│   ├── graph.py                  # Phase 3: LangGraph workflow
│   ├── nodes.py                  # LangGraph node implementations
│   ├── models.py                 # Pydantic models & state definitions
│   └── utils/
│       ├── __init__.py
│       ├── rate_limiter.py       # Browser fingerprint rate limiting
│       ├── cost_monitor.py       # Daily budget monitoring
│       ├── analytics.py          # Basic usage analytics
│       └── llm_factory.py        # Multi-model LLM initialization
├── data/
│   ├── raw/                      # Original CSV files (24 workout files)
│   │   ├── workout_routines.xlsx - Mike_2015.csv
│   │   ├── workout_routines.xlsx - Split System 1.csv
│   │   └── ...
│   └── processed/                # ChromaDB persistence directory
│       └── chroma.sqlite3
├── tests/
│   ├── __init__.py
│   ├── test_phase1_preprocessing.py
│   ├── test_phase2_rag.py
│   ├── test_phase3_graph.py
│   └── test_integration.py
├── .streamlit/
│   └── config.toml               # Streamlit theme & settings
├── .env.example                  # Environment variables template
├── .gitignore
├── requirements.txt
├── README.md                     # Setup & deployment instructions
└── docs/
    ├── ARCHITECTURE.md           # Detailed architecture notes
    └── DEPLOYMENT.md             # Deployment guide
```

---

## Phase-by-Phase Implementation Plan

### Phase 1: Data Preprocessing (ETL)

**Objective:** Convert ~24 unstructured CSV files into clean, metadata-rich LangChain Document objects.

**Success Criteria:**
- ✅ All 24 CSV files successfully parsed
- ✅ Headers correctly identified in each file
- ✅ Documents contain workout_style, muscle_group, source_file metadata
- ✅ Test script validates document count and metadata completeness

**Implementation Steps:**

1. **Create preprocessing module** (`src/preprocessing.py`)

```python
# Pseudocode structure

from typing import List
from langchain.docstore.document import Document
import pandas as pd
import glob
import os

class WorkoutPreprocessor:
    """
    Handles ETL for workout CSV files.
    Converts unstructured CSVs into structured Document objects.
    """
    
    def __init__(self, data_dir: str = "data/raw"):
        self.data_dir = data_dir
        self.documents = []
    
    def process_all_files(self) -> List[Document]:
        """
        Process all CSV files in data directory.
        
        Returns:
            List of Document objects with metadata
        """
        csv_files = glob.glob(f"{self.data_dir}/*.csv")
        
        for file_path in csv_files:
            try:
                docs = self._process_single_file(file_path)
                self.documents.extend(docs)
            except Exception as e:
                print(f"Error processing {file_path}: {e}")
                continue
        
        return self.documents
    
    def _process_single_file(self, file_path: str) -> List[Document]:
        """
        Process a single CSV file.
        
        Steps:
        1. Extract workout_style from filename
        2. Find header row (contains 'Exercise', 'Sets', 'Reps')
        3. Reload CSV with correct header
        4. Chunk by day/workout sections
        5. Create Document per chunk with metadata
        """
        # Extract workout style from filename
        workout_style = self._extract_workout_style(file_path)
        
        # Find header row
        header_row_idx = self._find_header_row(file_path)
        
        if header_row_idx is None:
            raise ValueError(f"No header row found in {file_path}")
        
        # Reload with correct header
        df = pd.read_csv(file_path, header=header_row_idx)
        df = self._clean_dataframe(df)
        
        # Chunk by workout days
        chunks = self._chunk_by_workout_day(df)
        
        # Create documents
        documents = []
        for chunk_info in chunks:
            doc = self._create_document(
                chunk_df=chunk_info['df'],
                workout_style=workout_style,
                muscle_group=chunk_info['muscle_group'],
                day_header=chunk_info['day_header'],
                source_file=os.path.basename(file_path)
            )
            documents.append(doc)
        
        return documents
    
    def _find_header_row(self, file_path: str) -> int:
        """
        Find row index containing column headers.
        Looks for keywords: 'Exercise', 'Sets', 'Reps'
        """
        # Implementation: scan rows for header keywords
        pass
    
    def _extract_workout_style(self, file_path: str) -> str:
        """
        Extract workout style from filename.
        Example: 'workout_routines.xlsx - Strength Phase I.csv' → 'Strength Phase I'
        """
        # Implementation: parse filename
        pass
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean dataframe:
        - Drop rows with all NaN
        - Standardize column names
        - Handle common formatting issues
        """
        # Implementation
        pass
    
    def _chunk_by_workout_day(self, df: pd.DataFrame) -> List[dict]:
        """
        Split dataframe into chunks by workout day.
        Day headers typically have format: "Monday(Chest)" or "Day 1"
        
        Returns:
            List of dicts with keys: df, muscle_group, day_header
        """
        # Implementation: identify day boundaries, split DataFrame
        pass
    
    def _extract_muscle_group(self, text: str) -> str:
        """
        Extract muscle group from day header.
        Examples:
        - "Monday(Chest)" → "chest"
        - "Day 1 - Back" → "back"
        - "Leg Day" → "legs"
        """
        # Implementation: regex + keyword matching
        pass
    
    def _create_document(
        self,
        chunk_df: pd.DataFrame,
        workout_style: str,
        muscle_group: str,
        day_header: str,
        source_file: str
    ) -> Document:
        """
        Create LangChain Document from workout chunk.
        
        page_content: Markdown table of exercises
        metadata: workout_style, muscle_group, source_file, day_header
        """
        # Convert DataFrame to markdown table
        page_content = chunk_df.to_markdown(index=False)
        
        metadata = {
            'workout_style': workout_style,
            'muscle_group': muscle_group.lower(),
            'source_file': source_file,
            'day_header': day_header,
            'num_exercises': len(chunk_df)
        }
        
        return Document(page_content=page_content, metadata=metadata)
```

2. **Create test script** (`tests/test_phase1_preprocessing.py`)

```python
# Pseudocode

import pytest
from src.preprocessing import WorkoutPreprocessor

def test_file_discovery():
    """Test that all CSV files are found"""
    preprocessor = WorkoutPreprocessor()
    # Assert: correct number of files found
    pass

def test_header_detection():
    """Test header row detection on sample files"""
    # Test with various CSV formats
    pass

def test_muscle_group_extraction():
    """Test muscle group extraction from various formats"""
    test_cases = [
        ("Monday(Chest)", "chest"),
        ("Day 1 - Back", "back"),
        ("Leg Day", "legs"),
    ]
    # Assert: extraction works correctly
    pass

def test_document_creation():
    """Test that Documents have correct structure and metadata"""
    preprocessor = WorkoutPreprocessor()
    documents = preprocessor.process_all_files()
    
    # Assert: 
    # - Documents list is not empty
    # - Each document has required metadata keys
    # - page_content is not empty
    # - metadata values are valid
    pass

def test_end_to_end_preprocessing():
    """Integration test for full preprocessing pipeline"""
    preprocessor = WorkoutPreprocessor()
    documents = preprocessor.process_all_files()
    
    # Assert:
    # - Expected number of documents created
    # - No duplicate content
    # - All unique workout_styles captured
    pass
```

3. **Run Phase 1**

```bash
# Execute preprocessing
python -m pytest tests/test_phase1_preprocessing.py -v

# If tests pass, generate documents for Phase 2
python -c "
from src.preprocessing import WorkoutPreprocessor
import pickle

preprocessor = WorkoutPreprocessor()
documents = preprocessor.process_all_files()

# Save for Phase 2
with open('data/processed/documents.pkl', 'wb') as f:
    pickle.dump(documents, f)

print(f'Processed {len(documents)} workout documents')
"
```

**Phase 1 Deliverables:**
- ✅ `src/preprocessing.py` (fully implemented)
- ✅ `tests/test_phase1_preprocessing.py` (all tests passing)
- ✅ `data/processed/documents.pkl` (serialized documents)
- ✅ Documentation of any CSV files that failed processing

---

### Phase 2: RAG Pipeline (Vector Store & Retrieval)

**Objective:** Create a persistent ChromaDB vector store with an effective retriever that supports metadata filtering.

**Success Criteria:**
- ✅ ChromaDB vector store created and persisted
- ✅ Retriever successfully filters by muscle_group
- ✅ Retriever successfully filters by workout_style
- ✅ Retrieval quality validated with test queries
- ✅ Vector store committed to repository

**Implementation Steps:**

1. **Create RAG module** (`src/rag.py`)

```python
# Pseudocode structure

from typing import List, Optional
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings
from langchain.docstore.document import Document
from langchain.schema import BaseRetriever
import os

class WorkoutRAG:
    """
    Manages vector store and retrieval for workout documents.
    """
    
    def __init__(
        self,
        embedding_model: str = "text-embedding-3-small",
        persist_directory: str = "data/processed/chroma_db",
        use_local_embeddings: bool = False
    ):
        self.persist_directory = persist_directory
        
        # Initialize embeddings
        if use_local_embeddings:
            from langchain.embeddings import HuggingFaceEmbeddings
            self.embeddings = HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2"
            )
        else:
            self.embeddings = OpenAIEmbeddings(model=embedding_model)
        
        self.vectorstore = None
        self.retriever = None
    
    def create_vectorstore(self, documents: List[Document]):
        """
        Create and persist ChromaDB vector store from documents.
        
        Args:
            documents: List of processed workout documents
        """
        print(f"Creating vector store with {len(documents)} documents...")
        
        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=self.persist_directory,
            collection_name="workout_collection"
        )
        
        print(f"Vector store persisted to {self.persist_directory}")
    
    def load_vectorstore(self):
        """
        Load existing ChromaDB vector store.
        """
        if not os.path.exists(self.persist_directory):
            raise FileNotFoundError(
                f"Vector store not found at {self.persist_directory}. "
                "Run create_vectorstore() first."
            )
        
        self.vectorstore = Chroma(
            persist_directory=self.persist_directory,
            embedding_function=self.embeddings,
            collection_name="workout_collection"
        )
        
        print(f"Loaded vector store from {self.persist_directory}")
    
    def get_retriever(
        self,
        search_type: str = "similarity",
        k: int = 5
    ) -> BaseRetriever:
        """
        Get retriever with configurable search parameters.
        
        Args:
            search_type: 'similarity' or 'mmr'
            k: Number of documents to retrieve
        
        Returns:
            Configured retriever
        """
        if self.vectorstore is None:
            raise ValueError("Vector store not initialized. Call load_vectorstore() first.")
        
        self.retriever = self.vectorstore.as_retriever(
            search_type=search_type,
            search_kwargs={"k": k}
        )
        
        return self.retriever
    
    def retrieve_with_filters(
        self,
        query: str,
        muscle_group: Optional[str] = None,
        workout_style: Optional[str] = None,
        k: int = 5
    ) -> List[Document]:
        """
        Retrieve documents with metadata filtering.
        
        Args:
            query: Search query
            muscle_group: Filter by muscle group (e.g., 'chest', 'back')
            workout_style: Filter by workout style (e.g., 'Strength', 'Size Building')
            k: Number of results
        
        Returns:
            List of filtered, relevant documents
        """
        # Build metadata filter
        filters = {}
        
        if muscle_group:
            filters['muscle_group'] = muscle_group.lower()
        
        if workout_style and workout_style.lower() != 'any':
            # Use contains filter for workout_style (partial match)
            filters['workout_style'] = {'$regex': f'.*{workout_style}.*', '$options': 'i'}
        
        # Execute retrieval
        if filters:
            results = self.vectorstore.similarity_search(
                query=query,
                k=k,
                filter=filters
            )
        else:
            results = self.vectorstore.similarity_search(query=query, k=k)
        
        return results
    
    def get_unique_metadata_values(self, key: str) -> List[str]:
        """
        Get unique values for a metadata key.
        Useful for UI dropdowns.
        
        Args:
            key: Metadata key ('muscle_group', 'workout_style', etc.)
        
        Returns:
            List of unique values
        """
        # Implementation: query all documents, extract unique metadata values
        pass
```

2. **Create test script** (`tests/test_phase2_rag.py`)

```python
# Pseudocode

import pytest
from src.rag import WorkoutRAG
from src.preprocessing import WorkoutPreprocessor

@pytest.fixture
def rag_instance():
    """Create RAG instance with test data"""
    rag = WorkoutRAG(persist_directory="data/processed/test_chroma_db")
    return rag

def test_vectorstore_creation(rag_instance):
    """Test vector store creation"""
    # Load test documents
    preprocessor = WorkoutPreprocessor()
    documents = preprocessor.process_all_files()
    
    # Create vector store
    rag_instance.create_vectorstore(documents)
    
    # Assert: vector store directory exists
    # Assert: can load vector store successfully
    pass

def test_basic_retrieval(rag_instance):
    """Test basic similarity search"""
    rag_instance.load_vectorstore()
    
    results = rag_instance.vectorstore.similarity_search(
        query="chest workout",
        k=5
    )
    
    # Assert: results returned
    # Assert: results contain chest exercises
    pass

def test_metadata_filtering_muscle_group(rag_instance):
    """Test filtering by muscle group"""
    rag_instance.load_vectorstore()
    
    results = rag_instance.retrieve_with_filters(
        query="workout routine",
        muscle_group="chest",
        k=5
    )
    
    # Assert: all results have muscle_group='chest'
    pass

def test_metadata_filtering_workout_style(rag_instance):
    """Test filtering by workout style"""
    rag_instance.load_vectorstore()
    
    results = rag_instance.retrieve_with_filters(
        query="strength training",
        workout_style="Strength",
        k=5
    )
    
    # Assert: all results contain 'Strength' in workout_style
    pass

def test_combined_filters(rag_instance):
    """Test multiple filters together"""
    rag_instance.load_vectorstore()
    
    results = rag_instance.retrieve_with_filters(
        query="build muscle",
        muscle_group="back",
        workout_style="Size Building",
        k=3
    )
    
    # Assert: results match both filters
    # Assert: appropriate number of results returned
    pass

def test_retrieval_quality(rag_instance):
    """Test retrieval returns relevant results"""
    rag_instance.load_vectorstore()
    
    test_queries = [
        ("chest exercises", "chest"),
        ("leg day routine", "legs"),
        ("back workout", "back"),
    ]
    
    for query, expected_muscle in test_queries:
        results = rag_instance.retrieve_with_filters(
            query=query,
            k=3
        )
        
        # Assert: at least one result contains expected muscle group
        pass
```

3. **Run Phase 2**

```bash
# Run tests
python -m pytest tests/test_phase2_rag.py -v

# If tests pass, create production vector store
python -c "
from src.preprocessing import WorkoutPreprocessor
from src.rag import WorkoutRAG

# Load documents
preprocessor = WorkoutPreprocessor()
documents = preprocessor.process_all_files()

# Create and persist vector store
rag = WorkoutRAG()
rag.create_vectorstore(documents)

print('Vector store created successfully!')
print(f'Location: {rag.persist_directory}')
"
```

**Phase 2 Deliverables:**
- ✅ `src/rag.py` (fully implemented)
- ✅ `tests/test_phase2_rag.py` (all tests passing)
- ✅ `data/processed/chroma_db/` (persisted vector store, committed to repo)
- ✅ Validation report showing retrieval quality metrics

---

### Phase 3: LangGraph Workflow (Stateful Conversation)

**Objective:** Build the LangGraph-based conversational workflow with human-in-the-loop capabilities.

**Success Criteria:**
- ✅ Graph state correctly manages conversation context
- ✅ Intent extraction node successfully parses user inputs
- ✅ Retrieval node integrates with RAG pipeline
- ✅ Conditional routing works for all scenarios
- ✅ "Why this exercise?" node provides explanations
- ✅ Graph can be invoked programmatically with test inputs

**Implementation Steps:**

1. **Define state model** (`src/models.py`)

```python
# Pseudocode

from typing import TypedDict, List, Optional, Literal
from langchain.docstore.document import Document

class WorkoutGraphState(TypedDict):
    """
    State object passed between LangGraph nodes.
    """
    # Conversation tracking
    conversation_history: List[tuple[str, str]]  # [(role, message), ...]
    current_step: str
    
    # User intent
    intent_muscle_group: Optional[str]
    intent_time_available: Optional[int]  # minutes
    intent_style: Optional[str]
    intent_confidence: Optional[float]  # 0.0 to 1.0
    
    # Retrieval results
    retrieved_workouts: List[Document]
    selected_workout_index: Optional[int]
    final_workout: Optional[str]
    
    # Human-in-the-loop
    user_question_type: Optional[Literal["clarification", "why", "modify", "general"]]
    explanation_context: Optional[str]
    
    # Metadata
    user_preferences: dict  # Additional user prefs
    error_message: Optional[str]

class WorkoutIntent(BaseModel):
    """Structured output from intent extraction"""
    muscle_group: Optional[str] = Field(description="Target muscle group")
    time_available: Optional[int] = Field(description="Workout duration in minutes")
    workout_style: Optional[str] = Field(description="Workout style preference")
    confidence: float = Field(description="Confidence score 0-1", ge=0.0, le=1.0)
    question_type: str = Field(description="Type of user input: clarification, why, modify, general")
```

2. **Implement graph nodes** (`src/nodes.py`)

```python
# Pseudocode

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.output_parsers import PydanticOutputParser
from src.models import WorkoutGraphState, WorkoutIntent
from src.rag import WorkoutRAG

# Initialize components (will be configured based on env vars)
llm = None  # Set in initialization
rag = None  # Set in initialization

def initialize_components(model_provider: str = "openai"):
    """Initialize LLM and RAG based on configuration"""
    global llm, rag
    
    # LLM initialization handled by llm_factory
    from src.utils.llm_factory import create_llm
    llm = create_llm(model_provider)
    
    # Load RAG
    rag = WorkoutRAG()
    rag.load_vectorstore()

# ============================================================================
# Greeting & Introduction
# ============================================================================

def greet_user(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Initial greeting node.
    Welcomes user and sets expectations.
    """
    greeting = """
    👋 **Welcome to the AI Workout Planner!**
    
    I'll help you find the perfect workout based on your goals.
    
    What muscle group would you like to train today?
    (e.g., chest, back, legs, shoulders, arms, full body)
    """
    
    state['conversation_history'].append(('assistant', greeting))
    state['current_step'] = 'greeting_complete'
    
    return state

# ============================================================================
# Intent Extraction
# ============================================================================

def extract_intent(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Extract structured intent from user message using LLM.
    Identifies muscle group, time, style, and question type.
    """
    # Get last user message
    user_message = state['conversation_history'][-1][1]
    
    # Use LLM with structured output
    parser = PydanticOutputParser(pydantic_object=WorkoutIntent)
    
    prompt = f"""
    Extract workout preferences and intent from the user's message.
    
    User message: "{user_message}"
    
    Previous context:
    - Muscle group: {state.get('intent_muscle_group', 'not specified')}
    - Time: {state.get('intent_time_available', 'not specified')}
    - Style: {state.get('intent_style', 'not specified')}
    
    Determine:
    1. Muscle group (chest, back, legs, etc.)
    2. Time available (extract number if mentioned)
    3. Workout style (strength, size building, circuit, etc.)
    4. Question type: 
       - "clarification": asking for info
       - "why": asking for explanation
       - "modify": requesting changes
       - "general": providing information
    5. Confidence (how sure you are about the extraction)
    
    {parser.get_format_instructions()}
    """
    
    response = llm.invoke(prompt)
    intent = parser.parse(response.content)
    
    # Update state with extracted intent
    if intent.muscle_group:
        state['intent_muscle_group'] = intent.muscle_group.lower()
    if intent.time_available:
        state['intent_time_available'] = intent.time_available
    if intent.workout_style:
        state['intent_style'] = intent.workout_style
    
    state['intent_confidence'] = intent.confidence
    state['user_question_type'] = intent.question_type
    
    return state

# ============================================================================
# Clarification Questions
# ============================================================================

def ask_missing_info(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Ask for any missing required information.
    """
    if not state.get('intent_muscle_group'):
        question = "What muscle group would you like to target? (e.g., chest, back, legs, shoulders, arms)"
    elif not state.get('intent_time_available'):
        question = f"Great! How much time do you have for your {state['intent_muscle_group']} workout? (e.g., 30, 45, 60+ minutes)"
    elif not state.get('intent_style'):
        question = "What workout style do you prefer? (Strength, Size Building, Circuit Training, or 'any')"
    else:
        # All info gathered
        return state
    
    state['conversation_history'].append(('assistant', question))
    state['current_step'] = 'gathering_info'
    
    return state

# ============================================================================
# Retrieval
# ============================================================================

def retrieve_workouts(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Query RAG system with user preferences.
    Apply metadata filters based on intent.
    """
    muscle = state.get('intent_muscle_group')
    style = state.get('intent_style', 'any')
    
    # Formulate search query
    query = f"{style} workout for {muscle}"
    
    # Retrieve with filters
    results = rag.retrieve_with_filters(
        query=query,
        muscle_group=muscle,
        workout_style=style if style != 'any' else None,
        k=5
    )
    
    state['retrieved_workouts'] = results
    state['current_step'] = 'retrieval_complete'
    
    return state

# ============================================================================
# Presentation
# ============================================================================

def present_single_workout(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Present a single workout plan to the user.
    """
    workout_doc = state['retrieved_workouts'][0]
    
    response = f"""
    ## 🏋️ Your Personalized Workout Plan
    
    **Style:** {workout_doc.metadata['workout_style']}
    **Focus:** {workout_doc.metadata['muscle_group'].title()}
    **Source:** {workout_doc.metadata['day_header']}
    
    {workout_doc.page_content}
    
    ---
    💬 Questions? Ask me:
    - "Why did you recommend [exercise]?"
    - "Can you modify this?"
    - "I need something different"
    """
    
    state['conversation_history'].append(('assistant', response))
    state['final_workout'] = workout_doc.page_content
    state['current_step'] = 'workout_presented'
    
    return state

def present_multiple_options(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Present multiple workout options for user selection.
    """
    workouts = state['retrieved_workouts'][:3]  # Show top 3
    
    options_text = "I found several great options for you:\n\n"
    
    for idx, doc in enumerate(workouts, 1):
        options_text += f"""
**Option {idx}: {doc.metadata['workout_style']}**
- Focus: {doc.metadata['muscle_group'].title()}
- From: {doc.metadata['day_header']}
- Exercises: {doc.metadata.get('num_exercises', 'N/A')}

"""
    
    options_text += "\nWhich option looks best? (Reply with 1, 2, or 3)"
    
    state['conversation_history'].append(('assistant', options_text))
    state['current_step'] = 'awaiting_selection'
    
    return state

def select_workout_option(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Process user's workout selection.
    """
    user_message = state['conversation_history'][-1][1].strip()
    
    # Parse selection (handle "1", "option 1", "first one", etc.)
    selection_idx = parse_selection(user_message)
    
    if selection_idx is None or selection_idx >= len(state['retrieved_workouts']):
        # Invalid selection
        state['conversation_history'].append((
            'assistant',
            "I didn't catch that. Please reply with 1, 2, or 3 to select your workout."
        ))
        return state
    
    state['selected_workout_index'] = selection_idx
    
    # Present the selected workout
    selected_doc = state['retrieved_workouts'][selection_idx]
    state['final_workout'] = selected_doc.page_content
    
    return present_single_workout(state)

def parse_selection(text: str) -> Optional[int]:
    """Helper to parse user's workout selection"""
    # Implementation: handle various formats
    # "1" → 0, "option 2" → 1, "the third one" → 2, etc.
    pass

# ============================================================================
# Explanation & Human-in-the-Loop
# ============================================================================

def explain_exercise(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Explain why a specific exercise was recommended.
    Responds to "why" questions.
    """
    user_message = state['conversation_history'][-1][1]
    workout_context = state.get('final_workout', '')
    
    # Use LLM to generate explanation
    prompt = f"""
    The user asked: "{user_message}"
    
    Workout context:
    {workout_context}
    
    Provide a clear, concise explanation (2-3 sentences) about:
    - Why this exercise is effective for their goal
    - What muscle groups it targets
    - How it fits into their workout plan
    
    Be encouraging and educational.
    """
    
    response = llm.invoke(prompt)
    explanation = response.content
    
    state['conversation_history'].append(('assistant', explanation))
    state['current_step'] = 'explanation_given'
    
    return state

# ============================================================================
# Error Handling
# ============================================================================

def handle_no_match(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Handle case where no workouts match user criteria.
    """
    message = """
    I couldn't find a workout that matches your exact criteria.
    
    Would you like to:
    1. Try a different muscle group
    2. Change the workout style
    3. See all available options
    
    Or let me know what you're looking for and I'll help you find something!
    """
    
    state['conversation_history'].append(('assistant', message))
    state['current_step'] = 'no_match'
    
    return state

def handle_error(state: WorkoutGraphState) -> WorkoutGraphState:
    """
    Generic error handler.
    """
    error_msg = state.get('error_message', 'An unexpected error occurred.')
    
    response = f"""
    ⚠️ {error_msg}
    
    Let's try again. What muscle group would you like to work on?
    """
    
    state['conversation_history'].append(('assistant', response))
    state['current_step'] = 'error_handled'
    
    return state
```

3. **Build the graph** (`src/graph.py`)

```python
# Pseudocode

from langgraph.graph import StateGraph, END
from src.models import WorkoutGraphState
from src import nodes

def create_workout_graph():
    """
    Build and compile the LangGraph workflow.
    
    Graph structure:
    greet_user → extract_intent → ask_missing_info (loop until complete)
    → retrieve_workouts → [conditional routing] → present/options/no_match
    → [human-in-the-loop] → explain/modify/end
    """
    
    # Initialize graph
    workflow = StateGraph(WorkoutGraphState)
    
    # Add nodes
    workflow.add_node("greet_user", nodes.greet_user)
    workflow.add_node("extract_intent", nodes.extract_intent)
    workflow.add_node("ask_missing_info", nodes.ask_missing_info)
    workflow.add_node("retrieve_workouts", nodes.retrieve_workouts)
    workflow.add_node("present_single", nodes.present_single_workout)
    workflow.add_node("present_options", nodes.present_multiple_options)
    workflow.add_node("select_option", nodes.select_workout_option)
    workflow.add_node("explain_exercise", nodes.explain_exercise)
    workflow.add_node("handle_no_match", nodes.handle_no_match)
    workflow.add_node("handle_error", nodes.handle_error)
    
    # Set entry point
    workflow.set_entry_point("greet_user")
    
    # Define edges
    workflow.add_edge("greet_user", "extract_intent")
    
    # After intent extraction, check if we have all info
    def should_ask_more_info(state: WorkoutGraphState) -> str:
        """Determine if we need more information"""
        if not state.get('intent_muscle_group'):
            return "ask_missing_info"
        if not state.get('intent_time_available'):
            return "ask_missing_info"
        if not state.get('intent_style'):
            return "ask_missing_info"
        return "retrieve_workouts"
    
    workflow.add_conditional_edges(
        "extract_intent",
        should_ask_more_info,
        {
            "ask_missing_info": "ask_missing_info",
            "retrieve_workouts": "retrieve_workouts"
        }
    )
    
    # After asking for info, go back to extract_intent
    workflow.add_edge("ask_missing_info", "extract_intent")
    
    # After retrieval, route based on results
    def route_after_retrieval(state: WorkoutGraphState) -> str:
        """Route based on retrieval results and user question type"""
        
        # Check for errors first
        if state.get('error_message'):
            return "handle_error"
        
        # No results found
        if not state.get('retrieved_workouts'):
            return "handle_no_match"
        
        # Check if user is asking "why"
        if state.get('user_question_type') == 'why':
            return "explain_exercise"
        
        # Single result
        if len(state['retrieved_workouts']) == 1:
            return "present_single"
        
        # Multiple results
        return "present_options"
    
    workflow.add_conditional_edges(
        "retrieve_workouts",
        route_after_retrieval,
        {
            "present_single": "present_single",
            "present_options": "present_options",
            "handle_no_match": "handle_no_match",
            "explain_exercise": "explain_exercise",
            "handle_error": "handle_error"
        }
    )
    
    # After presenting options, wait for selection
    workflow.add_edge("present_options", "select_option")
    
    # After selection, present the workout
    workflow.add_edge("select_option", "present_single")
    
    # Terminal nodes
    workflow.add_edge("present_single", END)
    workflow.add_edge("explain_exercise", END)
    workflow.add_edge("handle_no_match", END)
    workflow.add_edge("handle_error", END)
    
    # Compile graph
    app = workflow.compile()
    
    return app
```

4. **Create test script** (`tests/test_phase3_graph.py`)

```python
# Pseudocode

import pytest
from src.graph import create_workout_graph
from src.models import WorkoutGraphState
from src import nodes

# Initialize components
nodes.initialize_components(model_provider="openai")

@pytest.fixture
def graph_app():
    """Create compiled graph for testing"""
    return create_workout_graph()

def test_greeting_flow(graph_app):
    """Test initial greeting"""
    initial_state = WorkoutGraphState(
        conversation_history=[],
        current_step="start"
    )
    
    result = graph_app.invoke(initial_state)
    
    # Assert: greeting message in conversation history
    # Assert: current_step updated
    pass

def test_intent_extraction(graph_app):
    """Test intent extraction from user messages"""
    test_cases = [
        ("I want to train chest", {"muscle_group": "chest"}),
        ("45 minute back workout", {"muscle_group": "back", "time": 45}),
        ("strength training for legs", {"muscle_group": "legs", "style": "strength"}),
    ]
    
    for user_message, expected_intent in test_cases:
        state = WorkoutGraphState(
            conversation_history=[("user", user_message)],
            current_step="extract_intent"
        )
        
        result = nodes.extract_intent(state)
        
        # Assert: intent matches expected
        pass

def test_complete_workflow_single_result(graph_app):
    """Test end-to-end workflow with single workout result"""
    # Simulate user conversation
    conversations = [
        ("user", "I want to train chest"),
        ("user", "45 minutes"),
        ("user", "strength"),
    ]
    
    state = WorkoutGraphState(
        conversation_history=conversations,
        current_step="start"
    )
    
    result = graph_app.invoke(state)
    
    # Assert: final_workout is set
    # Assert: workout presented
    pass

def test_workflow_with_multiple_results(graph_app):
    """Test workflow when multiple workouts match"""
    conversations = [
        ("user", "chest workout"),
        ("user", "45 minutes"),
        ("user", "any style"),
        ("user", "2"),  # Select option 2
    ]
    
    state = WorkoutGraphState(
        conversation_history=conversations,
        current_step="start"
    )
    
    result = graph_app.invoke(state)
    
    # Assert: options presented
    # Assert: selection processed
    # Assert: final workout delivered
    pass

def test_why_question(graph_app):
    """Test 'why' explanation feature"""
    state = WorkoutGraphState(
        conversation_history=[
            ("user", "chest workout"),
            ("assistant", "Here's your workout..."),
            ("user", "Why did you recommend bench press?")
        ],
        current_step="workout_presented",
        final_workout="Sample workout with bench press",
        user_question_type="why"
    )
    
    result = nodes.explain_exercise(state)
    
    # Assert: explanation provided
    # Assert: explanation is relevant
    pass

def test_no_match_handling(graph_app):
    """Test handling when no workouts match criteria"""
    state = WorkoutGraphState(
        conversation_history=[("user", "underwater basket weaving workout")],
        current_step="retrieve_workouts",
        retrieved_workouts=[]
    )
    
    result = nodes.handle_no_match(state)
    
    # Assert: helpful fallback message
    pass
```

5. **Run Phase 3**

```bash
# Run tests
python -m pytest tests/test_phase3_graph.py -v

# Test interactive conversation
python -c "
from src.graph import create_workout_graph
from src import nodes

# Initialize
nodes.initialize_components()
app = create_workout_graph()

# Simulate conversation
state = {
    'conversation_history': [],
    'current_step': 'start'
}

print('=== Testing Workout Graph ===')
result = app.invoke(state)

for role, message in result['conversation_history']:
    print(f'{role.upper()}: {message}\n')
"
```

**Phase 3 Deliverables:**
- ✅ `src/models.py` (state definitions)
- ✅ `src/nodes.py` (all node implementations)
- ✅ `src/graph.py` (compiled graph)
- ✅ `tests/test_phase3_graph.py` (all tests passing)
- ✅ Documentation of conversation flows

---

### Phase 4: Streamlit UI & Protection Mechanisms

**Objective:** Build user-friendly Streamlit interface with rate limiting, cost monitoring, and analytics.

**Success Criteria:**
- ✅ Chat interface works smoothly
- ✅ Rate limiting prevents abuse (5 req/hour, 20 req/day)
- ✅ Cost monitoring enforces daily budget
- ✅ Model selection works in sidebar
- ✅ Analytics track basic usage metrics
- ✅ UI is responsive and intuitive

**Implementation Steps:**

1. **Create utility modules**

**Rate Limiter** (`src/utils/rate_limiter.py`)

```python
# Pseudocode

from datetime import datetime, timedelta
import json
import os
import hashlib

class RateLimiter:
    """
    Browser fingerprint-based rate limiting.
    """
    
    def __init__(
        self,
        max_requests_per_hour: int = 5,
        max_requests_per_day: int = 20,
        log_file: str = "data/rate_limits.json"
    ):
        self.max_per_hour = max_requests_per_hour
        self.max_per_day = max_requests_per_day
        self.log_file = log_file
    
    def get_fingerprint(self, session_info: dict) -> str:
        """
        Create fingerprint from browser/session info.
        
        Args:
            session_info: Dict with user_agent, screen_resolution, etc.
        
        Returns:
            Hashed fingerprint
        """
        # Create fingerprint from available info
        fingerprint_str = json.dumps(session_info, sort_keys=True)
        return hashlib.sha256(fingerprint_str.encode()).hexdigest()
    
    def check_rate_limit(self, fingerprint: str) -> tuple[bool, str]:
        """
        Check if user has exceeded rate limits.
        
        Returns:
            (allowed: bool, message: str)
        """
        now = datetime.now()
        logs = self._load_logs()
        
        if fingerprint not in logs:
            logs[fingerprint] = []
        
        # Filter recent requests
        user_requests = [
            datetime.fromisoformat(ts)
            for ts in logs[fingerprint]
        ]
        
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)
        
        recent_hour = [ts for ts in user_requests if ts > hour_ago]
        recent_day = [ts for ts in user_requests if ts > day_ago]
        
        # Check hourly limit
        if len(recent_hour) >= self.max_per_hour:
            mins_remaining = 60 - int((now - recent_hour[0]).total_seconds() / 60)
            return False, f"⏰ Hourly limit reached. Try again in {mins_remaining} minutes."
        
        # Check daily limit
        if len(recent_day) >= self.max_per_day:
            return False, """
            📊 **Daily limit reached (20 workouts)**
            
            **Options:**
            1. Try again tomorrow
            2. [Clone the GitHub repo](https://github.com/yourusername/workout-ai-planner) 
               and run with your own API key (~$0.02/workout)
            
            Thanks for trying the demo! 🙏
            """
        
        # Log this request
        logs[fingerprint].append(now.isoformat())
        
        # Clean old logs (keep last 24 hours only)
        logs[fingerprint] = [
            ts for ts in logs[fingerprint]
            if datetime.fromisoformat(ts) > day_ago
        ]
        
        self._save_logs(logs)
        
        remaining = self.max_per_day - len(recent_day) - 1
        return True, f"✅ Request allowed. {remaining} workouts remaining today."
    
    def _load_logs(self) -> dict:
        """Load rate limit logs from file"""
        # Implementation
        pass
    
    def _save_logs(self, logs: dict):
        """Save rate limit logs to file"""
        # Implementation
        pass
```

**Cost Monitor** (`src/utils/cost_monitor.py`)

```python
# Pseudocode

import json
from datetime import datetime

class CostMonitor:
    """
    Monitor and enforce daily API cost budget.
    """
    
    def __init__(
        self,
        daily_budget_usd: float = 5.0,
        cost_per_request: float = 0.02,
        log_file: str = "data/cost_log.json"
    ):
        self.daily_budget = daily_budget_usd
        self.cost_per_request = cost_per_request
        self.log_file = log_file
    
    def check_budget(self) -> tuple[bool, str]:
        """
        Check if daily budget exceeded.
        
        Returns:
            (allowed: bool, message: str)
        """
        today = datetime.now().date().isoformat()
        logs = self._load_logs()
        
        if today not in logs:
            logs[today] = {
                "requests": 0,
                "estimated_cost": 0.0
            }
        
        today_cost = logs[today]["estimated_cost"]
        
        # Check budget
        if today_cost >= self.daily_budget:
            return False, f"""
            💰 **Daily budget reached (${self.daily_budget:.2f})**
            
            The demo will be available again tomorrow.
            
            **Want unlimited access?**
            [Clone the repo](https://github.com/yourusername/workout-ai-planner) 
            and use your own API key!
            """
        
        # Log request
        logs[today]["requests"] += 1
        logs[today]["estimated_cost"] += self.cost_per_request
        
        self._save_logs(logs)
        
        remaining = self.daily_budget - logs[today]["estimated_cost"]
        return True, f"Budget remaining: ${remaining:.2f}"
    
    def _load_logs(self) -> dict:
        """Load cost logs"""
        # Implementation
        pass
    
    def _save_logs(self, logs: dict):
        """Save cost logs"""
        # Implementation
        pass
```

**Analytics** (`src/utils/analytics.py`)

```python
# Pseudocode

import json
from datetime import datetime
from typing import Dict, Any

class Analytics:
    """
    Track basic usage analytics.
    """
    
    def __init__(self, log_file: str = "data/analytics.jsonl"):
        self.log_file = log_file
    
    def log_interaction(
        self,
        event_type: str,
        metadata: Dict[str, Any]
    ):
        """
        Log an interaction event.
        
        Args:
            event_type: 'workout_generated', 'rate_limit_hit', 'error', etc.
            metadata: Additional context
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            **metadata
        }
        
        with open(self.log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get analytics summary.
        
        Returns:
            Dict with metrics: total_workouts, top_muscle_groups, etc.
        """
        # Implementation: read log file, compute aggregations
        pass
```

**LLM Factory** (`src/utils/llm_factory.py`)

```python
# Pseudocode

from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
import os

ModelProvider = Literal["openai", "anthropic", "google"]

def create_llm(
    provider: ModelProvider,
    model_name: str = None,
    temperature: float = 0.7
):
    """
    Create LLM instance based on provider.
    
    Args:
        provider: 'openai', 'anthropic', or 'google'
        model_name: Specific model (optional, uses defaults)
        temperature: Sampling temperature
    
    Returns:
        Configured LLM instance
    """
    
    if provider == "openai":
        model = model_name or "gpt-4o-mini"
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    elif provider == "anthropic":
        model = model_name or "claude-sonnet-4-20250514"
        return ChatAnthropic(
            model=model,
            temperature=temperature,
            api_key=os.getenv("ANTHROPIC_API_KEY")
        )
    
    elif provider == "google":
        model = model_name or "gemini-2.0-flash-exp"
        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature,
            google_api_key=os.getenv("GOOGLE_API_KEY")
        )
    
    else:
        raise ValueError(f"Unknown provider: {provider}")

def create_embeddings(provider: ModelProvider):
    """Create embeddings model based on provider"""
    # Similar structure to create_llm
    pass
```

2. **Build Streamlit app** (`app.py`)

```python
# Pseudocode

import streamlit as st
import os
from dotenv import load_dotenv
from src.graph import create_workout_graph
from src import nodes
from src.utils.rate_limiter import RateLimiter
from src.utils.cost_monitor import CostMonitor
from src.utils.analytics import Analytics

# Load environment variables
load_dotenv()

# Page config
st.set_page_config(
    page_title="AI Workout Planner",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# Sidebar Configuration
# ============================================================================

with st.sidebar:
    st.title("⚙️ Settings")
    
    # Model selection (for local use, hardcoded for demo)
    is_demo = os.getenv("IS_DEMO", "false").lower() == "true"
    
    if is_demo:
        model_provider = "openai"  # Hardcoded for demo
        st.info("Demo mode: Using GPT-4o-mini")
    else:
        model_provider = st.selectbox(
            "LLM Provider",
            options=["openai", "anthropic", "google"],
            index=0
        )
    
    # Display metrics
    st.subheader("📊 Session Stats")
    if "workout_count" in st.session_state:
        st.metric("Workouts Generated", st.session_state.workout_count)
    
    # Links
    st.markdown("---")
    st.markdown("""
    ### 🔗 Resources
    - [GitHub Repo](https://github.com/yourusername/workout-ai-planner)
    - [Blog Post](https://mikescorner.io/projects/workout-planner)
    - [About Me](https://mikescorner.io/about)
    """)

# ============================================================================
# Initialize Components
# ============================================================================

@st.cache_resource
def initialize_app(provider: str):
    """Initialize graph and components (cached)"""
    nodes.initialize_components(model_provider=provider)
    return create_workout_graph()

# Initialize
graph_app = initialize_app(model_provider)
rate_limiter = RateLimiter()
cost_monitor = CostMonitor()
analytics = Analytics()

# ============================================================================
# Session State Initialization
# ============================================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "graph_state" not in st.session_state:
    st.session_state.graph_state = {
        "conversation_history": [],
        "current_step": "start",
        "intent_muscle_group": None,
        "intent_time_available": None,
        "intent_style": None,
        "retrieved_workouts": [],
        "final_workout": None,
        "user_preferences": {}
    }

if "workout_count" not in st.session_state:
    st.session_state.workout_count = 0

# ============================================================================
# Main UI
# ============================================================================

st.title("🏋️ AI Workout Planner")
st.markdown("*Intelligent Conversational Agent powered by LangGraph*")

# Demo banner (if in demo mode)
if is_demo:
    st.info("""
    ℹ️ **Demo Mode** - Limited to 5 requests/hour, 20/day
    
    **Want unlimited access?**  
    Clone the [GitHub repo](https://github.com/yourusername/workout-ai-planner) 
    and run locally with your own API key (~$0.02/workout)
    """)

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ============================================================================
# User Input & Processing
# ============================================================================

if prompt := st.chat_input("Tell me about your workout goals..."):
    
    # Create browser fingerprint for rate limiting
    fingerprint_info = {
        "session_id": st.session_state.get("_session_id", "unknown"),
        # In production, add more browser info via custom component
    }
    
    from src.utils.rate_limiter import RateLimiter
    temp_limiter = RateLimiter()
    fingerprint = temp_limiter.get_fingerprint(fingerprint_info)
    
    # Check rate limit
    allowed, rate_message = rate_limiter.check_rate_limit(fingerprint)
    if not allowed:
        st.warning(rate_message)
        st.stop()
    
    # Check budget
    budget_ok, budget_message = cost_monitor.check_budget()
    if not budget_ok:
        st.error(budget_message)
        st.stop()
    
    # Display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Update graph state
    st.session_state.graph_state["conversation_history"].append(("user", prompt))
    
    # Process with LangGraph
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Invoke graph
                result = graph_app.invoke(st.session_state.graph_state)
                
                # Extract AI response
                if result["conversation_history"]:
                    ai_response = result["conversation_history"][-1][1]
                    st.markdown(ai_response)
                    
                    # Update UI state
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": ai_response
                    })
                    
                    # Update graph state
                    st.session_state.graph_state = result
                    
                    # Track analytics
                    if result.get("final_workout"):
                        st.session_state.workout_count += 1
                        analytics.log_interaction(
                            "workout_generated",
                            {
                                "muscle_group": result.get("intent_muscle_group"),
                                "style": result.get("intent_style"),
                                "model": model_provider
                            }
                        )
                
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
                analytics.log_interaction("error", {"error": str(e)})

# ============================================================================
# Footer
# ============================================================================

st.markdown("---")
st.caption("Built with LangGraph • Powered by AI • Created by Mike Sweatt")
```

3. **Streamlit configuration** (`.streamlit/config.toml`)

```toml
[theme]
primaryColor = "#FF6B6B"
backgroundColor = "#0E1117"
secondaryBackgroundColor = "#262730"
textColor = "#FAFAFA"
font = "sans serif"

[server]
maxUploadSize = 5
enableCORS = false
enableXsrfProtection = true
```

4. **Environment variables** (`.env.example`)

```bash
# LLM API Keys (choose one or multiple)
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here
GOOGLE_API_KEY=your_google_key_here

# Deployment Settings
IS_DEMO=false  # Set to 'true' for demo deployment

# Rate Limiting
MAX_REQUESTS_PER_HOUR=5
MAX_REQUESTS_PER_DAY=20

# Cost Monitoring
DAILY_BUDGET_USD=5.0
COST_PER_REQUEST=0.02
```

**Phase 4 Deliverables:**
- ✅ `app.py` (complete Streamlit app)
- ✅ `src/utils/*.py` (all utility modules)
- ✅ `.streamlit/config.toml` (theme configuration)
- ✅ `.env.example` (template for environment variables)
- ✅ Local testing completed

---

### Phase 5: Deployment & Integration

**Objective:** Deploy Streamlit app and integrate with mikescorner.io blog.

**Success Criteria:**
- ✅ App deployed to Streamlit Cloud
- ✅ Rate limiting and cost monitoring active
- ✅ Link added to mikescorner.io Projects page
- ✅ Analytics tracking operational
- ✅ GitHub repo public with comprehensive README

**Implementation Steps:**

1. **Prepare for deployment**

```bash
# Ensure all dependencies in requirements.txt
pip freeze > requirements.txt

# Test app locally
streamlit run app.py

# Commit ChromaDB to repo
git add data/processed/chroma_db/
git commit -m "Add pre-built vector store"
```

2. **Deploy to Streamlit Cloud**

Steps:
1. Push code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect GitHub repo
4. Configure secrets (API keys)
5. Deploy

**Streamlit Cloud Secrets:**
```toml
# In Streamlit Cloud dashboard, add secrets:
OPENAI_API_KEY = "your_key"
IS_DEMO = "true"
```

3. **Create Projects page on Vercel blog**

**File:** `src/pages/projects/workout-planner.tsx` (or equivalent in your setup)

```tsx
// Pseudocode - adapt to your blog's framework

export default function WorkoutPlannerProject() {
  return (
    <div className="project-page">
      <h1>AI Workout Planner</h1>
      
      <section className="description">
        <p>
          An intelligent conversational agent that recommends personalized 
          workout plans using LangGraph and RAG over my personal workout 
          library.
        </p>
        
        <h2>Key Features</h2>
        <ul>
          <li>Human-in-the-loop interactions</li>
          <li>Context-aware recommendations</li>
          <li>Multi-LLM support</li>
          <li>Conversational interface</li>
        </ul>
      </section>
      
      <section className="demo">
        <h2>Try It Out</h2>
        <a 
          href="https://your-app.streamlit.app" 
          target="_blank"
          className="demo-button"
        >
          Launch Demo →
        </a>
        <p className="demo-note">
          Limited to 20 workouts/day. For unlimited access, 
          see GitHub repo below.
        </p>
      </section>
      
      <section className="technical">
        <h2>Technical Details</h2>
        <ul>
          <li><strong>Framework:</strong> LangGraph</li>
          <li><strong>LLMs:</strong> OpenAI, Claude, Gemini</li>
          <li><strong>Vector Store:</strong> ChromaDB</li>
          <li><strong>UI:</strong> Streamlit</li>
        </ul>
        
        <a 
          href="https://github.com/yourusername/workout-ai-planner"
          target="_blank"
          className="github-link"
        >
          View on GitHub →
        </a>
      </section>
    </div>
  );
}
```

4. **Create comprehensive README**

**File:** `README.md`

```markdown
# 🏋️ AI Workout Planner

An intelligent conversational agent powered by **LangGraph** that provides personalized workout recommendations through natural dialogue.

## ✨ Features

- **Conversational Interface**: Natural back-and-forth interaction
- **Human-in-the-Loop**: Ask clarifying questions, get explanations
- **Multi-LLM Support**: Works with OpenAI, Claude, or Gemini
- **RAG-Powered**: Retrieves from 24+ curated workout routines
- **Smart Filtering**: Finds workouts by muscle group, style, and time

## 🚀 Quick Start

### Option 1: Try the Demo

[Launch Demo](https://your-app.streamlit.app) (Limited to 20 workouts/day)

### Option 2: Run Locally (Unlimited)

**Prerequisites:**
- Python 3.10+
- OpenAI/Anthropic/Google API key

**Installation:**

\`\`\`bash
# Clone repo
git clone https://github.com/yourusername/workout-ai-planner
cd workout-ai-planner

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Add your API key to .env

# Run app
streamlit run app.py
\`\`\`

**Cost:** ~$0.01-0.02 per workout generation

## 🏗️ Architecture

\`\`\`
User Input → LangGraph Workflow → RAG Retrieval → Response
     ↓              ↓                    ↓            ↓
  Streamlit    State Management    ChromaDB      LLM Generation
\`\`\`

### Tech Stack
- **Orchestration**: LangGraph
- **LLMs**: OpenAI GPT-4o-mini (default), Claude, Gemini
- **Vector Store**: ChromaDB
- **Embeddings**: OpenAI text-embedding-3-small
- **UI**: Streamlit

## 📊 Project Structure

\`\`\`
workout-ai-planner/
├── app.py                 # Streamlit UI
├── src/
│   ├── preprocessing.py   # CSV → Documents ETL
│   ├── rag.py            # Vector store & retrieval
│   ├── graph.py          # LangGraph workflow
│   ├── nodes.py          # Workflow nodes
│   └── utils/            # Rate limiting, analytics
├── data/
│   ├── raw/              # Workout CSV files
│   └── processed/        # ChromaDB
└── tests/                # Phase-based tests
\`\`\`

## 🧪 Development

Run tests for each phase:

\`\`\`bash
# Phase 1: Data preprocessing
pytest tests/test_phase1_preprocessing.py -v

# Phase 2: RAG pipeline
pytest tests/test_phase2_rag.py -v

# Phase 3: LangGraph workflow
pytest tests/test_phase3_graph.py -v
\`\`\`

## 🔐 Environment Variables

\`\`\`bash
# Required (choose one)
OPENAI_API_KEY=your_key
ANTHROPIC_API_KEY=your_key
GOOGLE_API_KEY=your_key

# Optional
IS_DEMO=false
MAX_REQUESTS_PER_DAY=20
DAILY_BUDGET_USD=5.0
\`\`\`

## 📝 How It Works

1. **User Input**: "I want to train chest"
2. **Intent Extraction**: LLM extracts muscle group, time, style
3. **RAG Retrieval**: Searches vector store with filters
4. **Smart Routing**: Presents single result or multiple options
5. **Human-in-the-Loop**: User can ask "why this exercise?" for explanations

## 🎯 Roadmap

- [ ] Streaming responses (Phase 2)
- [ ] Workout customization
- [ ] Save favorite workouts
- [ ] Mobile app version

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repo
2. Create a feature branch
3. Add tests
4. Submit a PR

## 📄 License

MIT License - feel free to use for personal projects

## 👤 Author

**Mike Sweatt**
- Website: [mikescorner.io](https://mikescorner.io)
- LinkedIn: [linkedin.com/in/mikesweatt](https://linkedin.com/in/mikesweatt)
- GitHub: [@yourusername](https://github.com/yourusername)

## 🙏 Acknowledgments

- Built with [LangGraph](https://github.com/langchain-ai/langgraph)
- Inspired by the power of human-in-the-loop AI systems

---

⭐ If you find this useful, please star the repo!
\`\`\`
```

5. **Final checklist**

- [ ] Code committed to GitHub
- [ ] README.md complete
- [ ] .env.example included
- [ ] requirements.txt finalized
- [ ] Streamlit app deployed
- [ ] Secrets configured in Streamlit Cloud
- [ ] Demo tested in production
- [ ] Rate limiting verified
- [ ] Cost monitoring verified
- [ ] Analytics operational
- [ ] Link added to mikescorner.io
- [ ] Blog post drafted (optional)

**Phase 5 Deliverables:**
- ✅ Live Streamlit app URL
- ✅ Public GitHub repository
- ✅ Integration with mikescorner.io
- ✅ Deployment documentation
- ✅ Production monitoring active

---

## Testing Guidelines

### Phase 1: Data Preprocessing
- **Unit Tests**: Header detection, muscle group extraction, filename parsing
- **Integration Test**: End-to-end CSV processing
- **Validation**: Manual review of sample documents

### Phase 2: RAG Pipeline
- **Unit Tests**: Vector store creation, retriever configuration
- **Integration Test**: Query → retrieve → filter workflow
- **Quality Test**: Retrieval relevance with sample queries

### Phase 3: LangGraph Workflow
- **Unit Tests**: Individual node logic
- **Integration Test**: Complete conversation flows
- **Edge Case Tests**: No matches, ambiguous input, error handling

### Phase 4: Streamlit UI
- **Manual Testing**: UI interaction flow
- **Rate Limiting Test**: Verify limits enforced
- **Cost Monitoring Test**: Verify budget enforcement
- **Cross-browser Test**: Chrome, Firefox, Safari

### Phase 5: Deployment
- **Production Test**: End-to-end on deployed app
- **Load Test**: Multiple concurrent users (if expecting traffic)
- **Monitoring**: Check logs for errors

---

## Analytics & Metrics

**Basic Metrics to Track:**

1. **Usage Metrics**
   - Total workouts generated
   - Unique users (fingerprints)
   - Average session length

2. **Intent Metrics**
   - Top muscle groups requested
   - Most popular workout styles
   - Average time preferences

3. **Performance Metrics**
   - Rate limit hits
   - Budget hits
   - Errors encountered

4. **Engagement Metrics**
   - "Why?" questions asked
   - Workout selections (when multiple options)
   - Return users

**Export Analytics:**

```python
# In src/utils/analytics.py

def export_summary_report():
    """Generate summary report for blog post"""
    # Read analytics.jsonl
    # Compute aggregations
    # Generate markdown report
    pass
```

---

## Deployment Options Comparison

| Option | Pros | Cons | Cost | Recommended For |
|--------|------|------|------|----------------|
| **Streamlit Cloud** | Free tier, easy setup, auto-deploys | Limited resources, public repos only | Free | Demo, personal projects |
| **Railway** | Better performance, private repos | Paid after free tier | ~$5-10/mo | Small production apps |
| **Heroku** | Established platform | Pricing increased | ~$7-25/mo | Medium traffic |
| **AWS/GCP** | Full control, scalable | Complex setup | Variable | High traffic, enterprise |

**Recommendation for this project:** Start with Streamlit Cloud for demo, consider Railway if traffic grows.

---

## Multi-Model Configuration

**Model Selection Logic:**

```python
# In app.py sidebar

model_configs = {
    "openai": {
        "default_model": "gpt-4o-mini",
        "alt_models": ["gpt-4o", "gpt-3.5-turbo"],
        "cost_per_1k_tokens": 0.0001
    },
    "anthropic": {
        "default_model": "claude-sonnet-4-20250514",
        "alt_models": ["claude-opus-4-20250514"],
        "cost_per_1k_tokens": 0.0003
    },
    "google": {
        "default_model": "gemini-2.0-flash-exp",
        "alt_models": ["gemini-pro"],
        "cost_per_1k_tokens": 0.00005
    }
}

# Allow users to select in sidebar (local mode only)
if not is_demo:
    selected_provider = st.selectbox("Provider", list(model_configs.keys()))
    selected_model = st.selectbox(
        "Model",
        [model_configs[selected_provider]["default_model"]] + 
        model_configs[selected_provider]["alt_models"]
    )
```

---

## Troubleshooting

### Common Issues

**Issue: Vector store not found**
```bash
# Solution: Create vector store
python -c "
from src.preprocessing import WorkoutPreprocessor
from src.rag import WorkoutRAG

docs = WorkoutPreprocessor().process_all_files()
rag = WorkoutRAG()
rag.create_vectorstore(docs)
"
```

**Issue: Rate limiting not working**
- Check `data/rate_limits.json` exists and is writable
- Verify fingerprinting logic returns consistent IDs

**Issue: Graph state not updating**
- Ensure `st.session_state.graph_state` is passed to `graph_app.invoke()`
- Check that state dictionary has all required keys

**Issue: High API costs**
- Switch to `gpt-4o-mini` (10x cheaper than gpt-4o)
- Lower `k` value in retriever (fewer documents retrieved)
- Enable cost monitoring kill switch

---

## Security Considerations

1. **API Key Protection**
   - Never commit `.env` file
   - Use Streamlit secrets for deployment
   - Rotate keys periodically

2. **Rate Limiting**
   - Browser fingerprinting is not foolproof
   - Consider adding CAPTCHA for high-traffic scenarios
   - Monitor for abuse patterns

3. **Input Validation**
   - LLM inputs are sanitized by LangChain
   - Monitor for prompt injection attempts
   - Log suspicious activity

4. **Data Privacy**
   - Don't log user PII
   - Use hashed fingerprints, not raw data
   - Comply with GDPR if serving EU users

---

## Performance Optimization

### Caching Strategies

```python
# In app.py

@st.cache_resource
def load_vector_store():
    """Cache vector store loading"""
    rag = WorkoutRAG()
    rag.load_vectorstore()
    return rag

@st.cache_data(ttl=3600)
def get_unique_muscle_groups():
    """Cache available muscle groups for 1 hour"""
    rag = load_vector_store()
    return rag.get_unique_metadata_values('muscle_group')
```

### Latency Reduction

- Use `gpt-4o-mini` (faster than gpt-4o)
- Reduce `k` in retrieval (5 → 3 documents)
- Pre-compute embeddings (done in Phase 2)
- Enable streaming in future version

---

## Future Enhancements

### Version 2 Features

1. **Streaming Responses**
   ```python
   # Use LangGraph streaming
   for chunk in graph_app.stream(state):
       st.write(chunk)
   ```

2. **Workout Customization**
   - Allow exercise swaps
   - Adjust rep/set schemes
   - Add/remove exercises

3. **User Accounts**
   - Save favorite workouts
   - Track progress
   - Personalized recommendations

4. **Mobile App**
   - React Native wrapper
   - Offline mode with cached workouts

5. **Advanced Analytics**
   - A/B test different prompts
   - Track user satisfaction
   - Optimize retrieval quality

---

## Resources & References

### LangGraph Documentation
- [Official Docs](https://langchain-ai.github.io/langgraph/)
- [Tutorials](https://github.com/langchain-ai/langgraph/tree/main/examples)

### RAG Best Practices
- [LangChain RAG Guide](https://python.langchain.com/docs/use_cases/question_answering/)
- [ChromaDB Docs](https://docs.trychroma.com/)

### Streamlit Resources
- [Streamlit Docs](https://docs.streamlit.io/)
- [Deployment Guide](https://docs.streamlit.io/streamlit-community-cloud)

---

## Project Timeline Estimate

| Phase | Estimated Time | Complexity |
|-------|---------------|------------|
| Phase 1: Preprocessing | 4-6 hours | Medium |
| Phase 2: RAG Pipeline | 3-4 hours | Medium |
| Phase 3: LangGraph | 8-12 hours | High |
| Phase 4: Streamlit UI | 4-6 hours | Medium |
| Phase 5: Deployment | 2-3 hours | Low |
| **Total** | **21-31 hours** | - |

*Assumes familiarity with Python and LangChain ecosystem*

---

## Success Metrics

### Phase Completion Criteria

**Phase 1:** All CSV files parsed, documents validated
**Phase 2:** Vector store created, retrieval working
**Phase 3:** Graph handles all conversation flows
**Phase 4:** UI functional, protections active
**Phase 5:** Live demo accessible, analytics tracking

### Project Success Metrics

- ✅ Demo used by 50+ users in first week
- ✅ <5% error rate in production
- ✅ Positive user feedback
- ✅ GitHub stars/forks
- ✅ Featured on mikescorner.io

---

## Contact & Support

**Project Maintainer:** Mike Sweatt

**Get Help:**
- GitHub Issues: [Report bugs or request features](https://github.com/yourusername/workout-ai-planner/issues)
- Email: your-email@example.com
- Blog: [mikescorner.io](https://mikescorner.io)

---

## License

MIT License - See LICENSE file for details

---

**Last Updated:** October 2025
**Version:** 1.0
**Status:** Ready for Implementation ✅

---

*This specification is designed to be used by AI coding assistants (Claude Code, GitHub Copilot, etc.) to implement the project end-to-end. Each phase is self-contained and testable.*
