"""RAG (Retrieval-Augmented Generation) pipeline for workout recommendations."""
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_community.embeddings import HuggingFaceEmbeddings


class WorkoutRAG:
    """RAG pipeline for retrieving workout plans with metadata filtering."""

    def __init__(
        self,
        embedding_model: str = "text-embedding-3-small",
        persist_directory: str = "data/processed/chroma_db",
        use_local_embeddings: bool = False,
    ):
        """Initialize the WorkoutRAG pipeline.

        Args:
            embedding_model: Name of the embedding model to use
            persist_directory: Directory to persist the vector store
            use_local_embeddings: If True, use local HuggingFace embeddings instead of OpenAI
        """
        self.embedding_model = embedding_model
        self.persist_directory = persist_directory
        self.use_local_embeddings = use_local_embeddings
        self.collection_name = "workout_collection"
        self.vectorstore = None

        # Initialize embedding function
        self.embedding_function = self._get_embedding_function()

    def _get_embedding_function(self):
        """Get the embedding function based on configuration.

        Returns:
            Embedding function (OpenAI or HuggingFace)
        """
        if self.use_local_embeddings:
            print("Using local HuggingFace embeddings (all-MiniLM-L6-v2)")
            return HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2",
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
        else:
            # Use OpenAI embeddings
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError(
                    "OPENAI_API_KEY not found in environment variables. "
                    "Either set it in .env or use use_local_embeddings=True"
                )
            print(f"Using OpenAI embeddings ({self.embedding_model})")
            return OpenAIEmbeddings(model=self.embedding_model)

    def create_vectorstore(self, documents: List[Document]):
        """Create a new vector store from documents.

        Args:
            documents: List of LangChain Document objects from preprocessing

        Raises:
            ValueError: If documents list is empty
        """
        if not documents:
            raise ValueError("Cannot create vector store from empty documents list")

        print(f"Creating vector store with {len(documents)} documents...")

        # Create ChromaDB vector store
        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embedding_function,
            collection_name=self.collection_name,
            persist_directory=self.persist_directory,
        )

        print(f"✓ Vector store created and persisted to {self.persist_directory}")
        print(f"  Collection: {self.collection_name}")
        print(f"  Documents: {len(documents)}")

    def load_vectorstore(self):
        """Load an existing vector store from disk.

        Raises:
            FileNotFoundError: If vector store doesn't exist at persist_directory
        """
        persist_path = Path(self.persist_directory)

        if not persist_path.exists():
            raise FileNotFoundError(
                f"Vector store not found at {self.persist_directory}. "
                f"Create it first using create_vectorstore()"
            )

        print(f"Loading vector store from {self.persist_directory}...")

        self.vectorstore = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embedding_function,
            persist_directory=self.persist_directory,
        )

        print(f"✓ Vector store loaded successfully")

    def get_retriever(self, search_type: str = "similarity", k: int = 5):
        """Get a retriever from the vector store.

        Args:
            search_type: Type of search ("similarity" or "mmr")
            k: Number of documents to retrieve

        Returns:
            Configured retriever object

        Raises:
            ValueError: If vector store hasn't been created or loaded
        """
        if self.vectorstore is None:
            raise ValueError(
                "Vector store not initialized. "
                "Call create_vectorstore() or load_vectorstore() first."
            )

        return self.vectorstore.as_retriever(
            search_type=search_type,
            search_kwargs={"k": k}
        )

    def retrieve_with_filters(
        self,
        query: str,
        muscle_group: Optional[str] = None,
        workout_style: Optional[str] = None,
        k: int = 5,
    ) -> List[Document]:
        """Retrieve documents with metadata filtering.

        This is the primary method for Phase 3 integration.

        Args:
            query: Natural language search query
            muscle_group: Filter for muscle group (e.g., "chest", "back")
            workout_style: Filter for workout style (e.g., "Strength", "Size Building")
            k: Number of documents to retrieve

        Returns:
            List of retrieved Document objects

        Raises:
            ValueError: If vector store hasn't been initialized
        """
        if self.vectorstore is None:
            raise ValueError(
                "Vector store not initialized. "
                "Call create_vectorstore() or load_vectorstore() first."
            )

        # Build metadata filters using proper ChromaDB syntax
        filters = self._build_filters(muscle_group, workout_style)

        # Perform retrieval with filters
        if filters:
            print(f"Retrieving with filters: {filters}")
            results = self.vectorstore.similarity_search(
                query=query,
                k=k,
                filter=filters
            )
        else:
            # No filters, just similarity search
            results = self.vectorstore.similarity_search(query=query, k=k)

        print(f"✓ Retrieved {len(results)} documents")
        return results

    def _build_filters(
        self,
        muscle_group: Optional[str] = None,
        workout_style: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Build metadata filters with proper ChromaDB syntax.

        ChromaDB requires multiple conditions to be wrapped in $and operator.
        ChromaDB does NOT support regex, so we use exact match on normalized categories.

        Args:
            muscle_group: Filter for muscle group (exact match)
            workout_style: Filter for workout style category (exact match on normalized category)

        Returns:
            Filter dictionary or None if no filters
        """
        filter_conditions = []

        if muscle_group:
            # Exact match, lowercase
            filter_conditions.append({"muscle_group": muscle_group.lower()})

        if workout_style and workout_style.lower() != "any":
            # Normalize workout style to category for exact match
            # User can pass "Strength", "strength", or full name "Strength Phase I"
            # All map to the normalized category
            category = self._normalize_workout_style_to_category(workout_style)
            filter_conditions.append({"workout_style_category": category})

        # Return None if no filters, single filter if only one,
        # or $and operator if multiple filters
        if not filter_conditions:
            return None
        elif len(filter_conditions) == 1:
            return filter_conditions[0]
        else:
            return {"$and": filter_conditions}

    def _normalize_workout_style_to_category(self, workout_style: str) -> str:
        """Normalize user input workout style to category.

        Args:
            workout_style: User input (e.g., "Strength", "strength", "Strength Phase I")

        Returns:
            Normalized category (e.g., "strength")
        """
        style_lower = workout_style.lower()

        # Map user input to categories (same logic as preprocessing)
        if "strength" in style_lower:
            return "strength"
        elif "size" in style_lower or "muscle up" in style_lower:
            return "size"
        elif "circuit" in style_lower:
            return "circuit"
        elif "platinum" in style_lower:
            return "platinum"
        elif "physique" in style_lower or "edge" in style_lower:
            return "physique"
        elif "split" in style_lower:
            return "split"
        else:
            return "other"

    def get_unique_metadata_values(self, key: str) -> List[str]:
        """Get unique values for a metadata field.

        Useful for populating UI dropdowns (muscle groups, workout styles, etc.).

        Args:
            key: Metadata key to extract unique values for

        Returns:
            Sorted list of unique values

        Raises:
            ValueError: If vector store hasn't been initialized
        """
        if self.vectorstore is None:
            raise ValueError(
                "Vector store not initialized. "
                "Call create_vectorstore() or load_vectorstore() first."
            )

        # Get all documents (this is a simple approach, could be optimized)
        all_docs = self.vectorstore.similarity_search("", k=1000)

        # Extract unique values for the key
        unique_values = set()
        for doc in all_docs:
            if key in doc.metadata:
                unique_values.add(doc.metadata[key])

        return sorted(list(unique_values))


if __name__ == "__main__":
    """Example usage and testing."""
    from preprocessing import WorkoutPreprocessor

    # Load documents from Phase 1
    print("="*60)
    print("Phase 2: RAG Pipeline - Example Usage")
    print("="*60)

    # Option 1: Load from pickle
    # documents = WorkoutPreprocessor.load_documents("data/processed/documents.pkl")

    # Option 2: Process fresh
    preprocessor = WorkoutPreprocessor()
    documents = preprocessor.process_all_files()

    # Create RAG instance
    rag = WorkoutRAG(use_local_embeddings=False)

    # Create vector store
    rag.create_vectorstore(documents)

    # Test retrieval
    print("\n" + "="*60)
    print("Testing Retrieval")
    print("="*60)

    # Test 1: Basic query
    print("\n1. Basic query: 'chest workout'")
    results = rag.retrieve_with_filters(query="chest workout", k=3)
    for i, doc in enumerate(results, 1):
        print(f"\nResult {i}:")
        print(f"  Muscle: {doc.metadata['muscle_group']}")
        print(f"  Style: {doc.metadata['workout_style']}")
        print(f"  Day: {doc.metadata['day_header']}")

    # Test 2: With muscle group filter
    print("\n2. Query with muscle filter: 'workout' + muscle='back'")
    results = rag.retrieve_with_filters(
        query="workout",
        muscle_group="back",
        k=3
    )
    for i, doc in enumerate(results, 1):
        print(f"\nResult {i}:")
        print(f"  Muscle: {doc.metadata['muscle_group']}")
        print(f"  Style: {doc.metadata['workout_style']}")

    # Test 3: Combined filters
    print("\n3. Combined filters: muscle='legs' + style='Strength'")
    results = rag.retrieve_with_filters(
        query="leg exercises",
        muscle_group="legs",
        workout_style="Strength",
        k=3
    )
    for i, doc in enumerate(results, 1):
        print(f"\nResult {i}:")
        print(f"  Muscle: {doc.metadata['muscle_group']}")
        print(f"  Style: {doc.metadata['workout_style']}")

    # Get unique metadata values
    print("\n" + "="*60)
    print("Unique Metadata Values")
    print("="*60)
    muscle_groups = rag.get_unique_metadata_values("muscle_group")
    workout_styles = rag.get_unique_metadata_values("workout_style")

    print(f"\nMuscle Groups ({len(muscle_groups)}): {', '.join(muscle_groups)}")
    print(f"\nWorkout Styles ({len(workout_styles)}):")
    for style in workout_styles:
        print(f"  - {style}")
