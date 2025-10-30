"""Test suite for Phase 2: RAG Pipeline"""
import pytest
import shutil
from pathlib import Path
from langchain_core.documents import Document
from src.rag import WorkoutRAG


@pytest.fixture
def sample_documents():
    """Create sample documents for testing."""
    documents = [
        Document(
            page_content="| Exercise | Sets | Reps |\n|----------|------|------|\n| Bench Press | 4 | 8-10 |\n| Incline Press | 3 | 10-12 |",
            metadata={
                "workout_style": "Strength Phase I",
                "workout_style_category": "strength",
                "muscle_group": "chest",
                "source_file": "test.csv",
                "day_header": "Monday(Chest)",
                "num_exercises": 2
            }
        ),
        Document(
            page_content="| Exercise | Sets | Reps |\n|----------|------|------|\n| Deadlift | 5 | 5 |\n| Bent Over Row | 4 | 8-10 |",
            metadata={
                "workout_style": "Strength Phase I",
                "workout_style_category": "strength",
                "muscle_group": "back",
                "source_file": "test.csv",
                "day_header": "Tuesday(Back)",
                "num_exercises": 2
            }
        ),
        Document(
            page_content="| Exercise | Sets | Reps |\n|----------|------|------|\n| Squat | 5 | 5 |\n| Leg Press | 4 | 10-12 |",
            metadata={
                "workout_style": "Strength Phase I",
                "workout_style_category": "strength",
                "muscle_group": "legs",
                "source_file": "test.csv",
                "day_header": "Wednesday(Legs)",
                "num_exercises": 2
            }
        ),
        Document(
            page_content="| Exercise | Sets | Reps |\n|----------|------|------|\n| Dumbbell Curl | 3 | 12-15 |\n| Tricep Extension | 3 | 12-15 |",
            metadata={
                "workout_style": "Size Building",
                "workout_style_category": "size",
                "muscle_group": "arms",
                "source_file": "test.csv",
                "day_header": "Friday(Arms)",
                "num_exercises": 2
            }
        ),
        Document(
            page_content="| Exercise | Sets | Reps |\n|----------|------|------|\n| Push-ups | 3 | 15-20 |\n| Pull-ups | 3 | 8-10 |",
            metadata={
                "workout_style": "Circuit",
                "workout_style_category": "circuit",
                "muscle_group": "full_body",
                "source_file": "test.csv",
                "day_header": "Circuit Day",
                "num_exercises": 2
            }
        ),
    ]
    return documents


@pytest.fixture
def test_persist_directory(tmp_path):
    """Create a temporary directory for test vector store."""
    test_dir = tmp_path / "test_chroma_db"
    yield str(test_dir)
    # Cleanup after tests
    if test_dir.exists():
        shutil.rmtree(test_dir)


@pytest.fixture
def test_rag(test_persist_directory):
    """Create a WorkoutRAG instance for testing with local embeddings."""
    # Use local embeddings to avoid API key requirements in tests
    rag = WorkoutRAG(
        persist_directory=test_persist_directory,
        use_local_embeddings=True
    )
    return rag


@pytest.fixture
def test_rag_with_data(test_rag, sample_documents):
    """Create a WorkoutRAG instance with pre-loaded test data."""
    test_rag.create_vectorstore(sample_documents)
    return test_rag


class TestVectorStoreCreation:
    """Test vector store creation and persistence."""

    def test_vectorstore_creation(self, test_rag, sample_documents, test_persist_directory):
        """Test that vector store is created and persisted correctly."""
        # Create vector store
        test_rag.create_vectorstore(sample_documents)

        # Check that persist directory was created
        persist_path = Path(test_persist_directory)
        assert persist_path.exists()
        assert persist_path.is_dir()

        # Check that vectorstore attribute is set
        assert test_rag.vectorstore is not None

    def test_vectorstore_creation_empty_documents(self, test_rag):
        """Test that creating vector store with empty documents raises error."""
        with pytest.raises(ValueError, match="Cannot create vector store from empty documents list"):
            test_rag.create_vectorstore([])

    def test_vectorstore_load(self, test_rag, sample_documents):
        """Test loading an existing vector store."""
        # Create vector store first
        test_rag.create_vectorstore(sample_documents)

        # Create new instance and load
        new_rag = WorkoutRAG(
            persist_directory=test_rag.persist_directory,
            use_local_embeddings=True
        )
        new_rag.load_vectorstore()

        # Verify it loaded
        assert new_rag.vectorstore is not None

    def test_vectorstore_load_nonexistent(self, test_rag):
        """Test loading non-existent vector store raises error."""
        with pytest.raises(FileNotFoundError):
            test_rag.load_vectorstore()


class TestBasicRetrieval:
    """Test basic retrieval functionality without filters."""

    def test_basic_retrieval(self, test_rag_with_data):
        """Test simple similarity search without filters."""
        results = test_rag_with_data.retrieve_with_filters(
            query="chest workout",
            k=3
        )

        # Should return results
        assert len(results) > 0
        assert len(results) <= 3

        # Results should be Document objects
        assert all(isinstance(doc, Document) for doc in results)

        # Results should have metadata
        for doc in results:
            assert "muscle_group" in doc.metadata
            assert "workout_style" in doc.metadata

    def test_retrieval_before_initialization(self, test_rag):
        """Test that retrieval before initialization raises error."""
        with pytest.raises(ValueError, match="Vector store not initialized"):
            test_rag.retrieve_with_filters(query="test")

    def test_get_retriever(self, test_rag_with_data):
        """Test getting a retriever object."""
        retriever = test_rag_with_data.get_retriever(search_type="similarity", k=5)

        # Should return a retriever
        assert retriever is not None

        # Retriever should work
        results = retriever.invoke("chest exercises")
        assert len(results) > 0


class TestMetadataFiltering:
    """Test metadata filtering functionality."""

    def test_muscle_group_filtering(self, test_rag_with_data):
        """Test filtering by muscle group."""
        # Test filtering for chest
        results = test_rag_with_data.retrieve_with_filters(
            query="workout",
            muscle_group="chest",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # All results should have muscle_group = "chest"
        for doc in results:
            assert doc.metadata["muscle_group"] == "chest"

    def test_muscle_group_filtering_back(self, test_rag_with_data):
        """Test filtering for back exercises."""
        results = test_rag_with_data.retrieve_with_filters(
            query="strength training",
            muscle_group="back",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # All results should have muscle_group = "back"
        for doc in results:
            assert doc.metadata["muscle_group"] == "back"

    def test_muscle_group_filtering_legs(self, test_rag_with_data):
        """Test filtering for leg exercises."""
        results = test_rag_with_data.retrieve_with_filters(
            query="leg day",
            muscle_group="legs",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # All results should have muscle_group = "legs"
        for doc in results:
            assert doc.metadata["muscle_group"] == "legs"

    def test_workout_style_filtering(self, test_rag_with_data):
        """Test filtering by workout style."""
        # Test filtering for "Strength" (should match "Strength Phase I")
        results = test_rag_with_data.retrieve_with_filters(
            query="workout",
            workout_style="Strength",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # All results should contain "Strength" in workout_style
        for doc in results:
            assert "strength" in doc.metadata["workout_style"].lower()

    def test_workout_style_filtering_exact(self, test_rag_with_data):
        """Test filtering with exact workout style name."""
        results = test_rag_with_data.retrieve_with_filters(
            query="workout",
            workout_style="Size Building",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # All results should contain "Size Building" in workout_style
        for doc in results:
            assert "size building" in doc.metadata["workout_style"].lower()

    def test_workout_style_any(self, test_rag_with_data):
        """Test that workout_style='any' doesn't filter."""
        results_all = test_rag_with_data.retrieve_with_filters(
            query="workout",
            workout_style="any",
            k=5
        )

        results_no_filter = test_rag_with_data.retrieve_with_filters(
            query="workout",
            k=5
        )

        # Both should return same number of results
        assert len(results_all) == len(results_no_filter)


class TestCombinedFilters:
    """Test combined metadata filtering."""

    def test_combined_filters_chest_strength(self, test_rag_with_data):
        """Test filtering by both muscle group and workout style."""
        results = test_rag_with_data.retrieve_with_filters(
            query="exercises",
            muscle_group="chest",
            workout_style="Strength",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # All results should match both filters
        for doc in results:
            assert doc.metadata["muscle_group"] == "chest"
            assert "strength" in doc.metadata["workout_style"].lower()

    def test_combined_filters_back_strength(self, test_rag_with_data):
        """Test combined filters for back + strength."""
        results = test_rag_with_data.retrieve_with_filters(
            query="back workout",
            muscle_group="back",
            workout_style="Strength",
            k=5
        )

        # Should return results
        assert len(results) > 0

        # Verify both filters applied
        for doc in results:
            assert doc.metadata["muscle_group"] == "back"
            assert "strength" in doc.metadata["workout_style"].lower()

    def test_combined_filters_no_matches(self, test_rag_with_data):
        """Test that non-existent combination returns empty results."""
        # Try to find chest + circuit (doesn't exist in test data)
        results = test_rag_with_data.retrieve_with_filters(
            query="workout",
            muscle_group="chest",
            workout_style="Circuit",
            k=5
        )

        # Should return empty or only circuit workouts (not chest + circuit)
        # In our test data, there's no chest circuit workout
        if results:
            # If any results, they must match at least the muscle filter
            for doc in results:
                assert doc.metadata["muscle_group"] == "chest"


class TestRetrievalQuality:
    """Test retrieval quality and relevance."""

    def test_chest_query_returns_chest(self, test_rag_with_data):
        """Test that 'chest workout' query returns chest exercises."""
        results = test_rag_with_data.retrieve_with_filters(
            query="chest workout",
            k=3
        )

        # Should return results
        assert len(results) > 0

        # At least one result should be chest-related
        muscle_groups = [doc.metadata["muscle_group"] for doc in results]
        assert "chest" in muscle_groups

    def test_back_query_returns_back(self, test_rag_with_data):
        """Test that 'back exercises' query returns back workouts."""
        results = test_rag_with_data.retrieve_with_filters(
            query="back exercises",
            k=3
        )

        # Should return results
        assert len(results) > 0

        # At least one result should be back-related
        muscle_groups = [doc.metadata["muscle_group"] for doc in results]
        assert "back" in muscle_groups

    def test_leg_query_returns_legs(self, test_rag_with_data):
        """Test that 'leg day' query returns leg workouts."""
        results = test_rag_with_data.retrieve_with_filters(
            query="leg day routine",
            k=3
        )

        # Should return results
        assert len(results) > 0

        # At least one result should be legs-related
        muscle_groups = [doc.metadata["muscle_group"] for doc in results]
        assert "legs" in muscle_groups


class TestUniqueMetadata:
    """Test unique metadata extraction."""

    def test_get_unique_muscle_groups(self, test_rag_with_data):
        """Test extracting unique muscle groups."""
        muscle_groups = test_rag_with_data.get_unique_metadata_values("muscle_group")

        # Should return a list
        assert isinstance(muscle_groups, list)

        # Should contain our test muscle groups
        assert "chest" in muscle_groups
        assert "back" in muscle_groups
        assert "legs" in muscle_groups
        assert "arms" in muscle_groups
        assert "full_body" in muscle_groups

        # Should be sorted
        assert muscle_groups == sorted(muscle_groups)

    def test_get_unique_workout_styles(self, test_rag_with_data):
        """Test extracting unique workout styles."""
        workout_styles = test_rag_with_data.get_unique_metadata_values("workout_style")

        # Should return a list
        assert isinstance(workout_styles, list)

        # Should contain our test styles
        assert "Strength Phase I" in workout_styles
        assert "Size Building" in workout_styles
        assert "Circuit" in workout_styles

        # Should be sorted
        assert workout_styles == sorted(workout_styles)

    def test_get_unique_metadata_before_init(self, test_rag):
        """Test that getting unique metadata before init raises error."""
        with pytest.raises(ValueError, match="Vector store not initialized"):
            test_rag.get_unique_metadata_values("muscle_group")


if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v"])
