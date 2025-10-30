"""Script to create the production vector store for the AI Workout Planner."""
from dotenv import load_dotenv
from src.preprocessing import WorkoutPreprocessor
from src.rag import WorkoutRAG

# Load environment variables from .env file
load_dotenv()


def main():
    """Create and persist the production vector store."""
    print("="*60)
    print("AI Workout Planner - Vector Store Creation")
    print("="*60)

    # Step 1: Load documents from Phase 1
    print("\n[1/3] Loading documents from Phase 1...")

    try:
        # Try loading from pickle first
        documents = WorkoutPreprocessor.load_documents("data/processed/documents.pkl")
    except FileNotFoundError:
        # If pickle doesn't exist, process from CSV
        print("  documents.pkl not found, processing CSV files...")
        preprocessor = WorkoutPreprocessor()
        documents = preprocessor.process_all_files()
        preprocessor.save_documents(documents, "data/processed/documents.pkl")

    print(f"  ✓ Loaded {len(documents)} documents")

    # Step 2: Create RAG instance
    print("\n[2/3] Initializing RAG pipeline...")
    print("  Note: This uses OpenAI embeddings (requires OPENAI_API_KEY)")
    print("  To use local embeddings instead, set use_local_embeddings=True")

    # Use OpenAI embeddings by default for better quality
    # Set use_local_embeddings=True to avoid API costs
    rag = WorkoutRAG(
        embedding_model="text-embedding-3-small",
        persist_directory="data/processed/chroma_db",
        use_local_embeddings=False  # Change to True for local embeddings
    )

    # Step 3: Create and persist vector store
    print("\n[3/3] Creating vector store...")
    rag.create_vectorstore(documents)

    # Print statistics
    print("\n" + "="*60)
    print("Vector Store Statistics")
    print("="*60)

    muscle_groups = rag.get_unique_metadata_values("muscle_group")
    workout_styles = rag.get_unique_metadata_values("workout_style")

    print(f"\nTotal Documents: {len(documents)}")
    print(f"Unique Muscle Groups ({len(muscle_groups)}): {', '.join(muscle_groups)}")
    print(f"\nUnique Workout Styles ({len(workout_styles)}):")
    for style in workout_styles:
        print(f"  - {style}")

    # Test retrieval
    print("\n" + "="*60)
    print("Testing Retrieval")
    print("="*60)

    test_queries = [
        ("chest workout", "chest", None),
        ("back exercises", "back", "Strength"),
        ("leg day", "legs", None),
    ]

    for query, muscle, style in test_queries:
        print(f"\nQuery: '{query}' | Muscle: {muscle} | Style: {style}")
        results = rag.retrieve_with_filters(
            query=query,
            muscle_group=muscle,
            workout_style=style,
            k=2
        )

        for i, doc in enumerate(results, 1):
            print(f"  {i}. {doc.metadata['day_header']} - {doc.metadata['workout_style']}")

    print("\n" + "="*60)
    print("✓ Vector Store Creation Complete!")
    print("="*60)
    print(f"\nLocation: data/processed/chroma_db/")
    print(f"Collection: workout_collection")
    print(f"\nYou can now proceed to Phase 3 (LangGraph Workflow)")


if __name__ == "__main__":
    main()
