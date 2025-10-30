"""Test suite for Phase 1: Data Preprocessing"""
import pytest
import pandas as pd
from pathlib import Path
from src.preprocessing import WorkoutPreprocessor


@pytest.fixture
def preprocessor():
    """Create a WorkoutPreprocessor instance."""
    return WorkoutPreprocessor(data_dir="data/raw")


@pytest.fixture
def sample_df_with_header():
    """Create a sample DataFrame with header row."""
    data = {
        "Title Row": ["Some Title", "Another Title", "Exercise", "Bench Press", "Squats"],
        "Column 2": ["", "", "Sets", "4", "5"],
        "Column 3": ["", "", "Reps", "8-10", "10-12"],
        "Column 4": ["", "", "Weight", "185", "225"],
    }
    return pd.DataFrame(data)


@pytest.fixture
def sample_df_with_day_headers():
    """Create a sample DataFrame with workout day headers."""
    data = {
        "Exercise": ["Monday(Chest)", "Bench Press", "Incline Press", "Tuesday(Back)", "Deadlift", "Rows"],
        "Sets": ["", "4", "3", "", "5", "4"],
        "Reps": ["", "8-10", "10-12", "", "5", "8-10"],
    }
    return pd.DataFrame(data)


class TestFileDiscovery:
    """Test CSV file discovery functionality."""

    def test_file_discovery(self, preprocessor):
        """Test that CSV files are discovered in data/raw directory."""
        csv_files = preprocessor.discover_csv_files()

        # Should find CSV files (if data/raw exists and contains CSVs)
        assert isinstance(csv_files, list)

        # If files exist, they should be Path objects
        if csv_files:
            assert all(isinstance(f, Path) for f in csv_files)
            assert all(f.suffix == ".csv" for f in csv_files)

    def test_file_discovery_empty_dir(self):
        """Test file discovery with non-existent directory."""
        preprocessor = WorkoutPreprocessor(data_dir="nonexistent_directory")
        csv_files = preprocessor.discover_csv_files()

        assert csv_files == []


class TestHeaderDetection:
    """Test header row detection functionality."""

    def test_header_detection_with_title_rows(self, preprocessor, sample_df_with_header):
        """Test that header row is correctly identified when title rows exist."""
        header_row = preprocessor._find_header_row(sample_df_with_header)

        # Header row should be at index 2 (where "Exercise", "Sets", "Reps" are)
        assert header_row == 2

    def test_header_detection_first_row(self, preprocessor):
        """Test header detection when header is in first row."""
        df = pd.DataFrame({
            "Col1": ["Exercise", "Bench Press", "Squats"],
            "Col2": ["Sets", "4", "5"],
            "Col3": ["Reps", "8-10", "10-12"],
        })

        header_row = preprocessor._find_header_row(df)

        # Should find header in row 0 (where "Exercise", "Sets", "Reps" appear)
        assert header_row == 0

    def test_header_detection_no_header(self, preprocessor):
        """Test header detection with no valid header."""
        df = pd.DataFrame({
            "Col1": ["data1", "data2"],
            "Col2": ["data3", "data4"],
        })

        header_row = preprocessor._find_header_row(df)

        # Should return None if no header found
        assert header_row is None


class TestMuscleGroupExtraction:
    """Test muscle group extraction from day headers."""

    @pytest.mark.parametrize("day_header,expected_muscle", [
        ("Monday(Chest)", "chest"),
        ("Day 1 - Back", "back"),
        ("Leg Day", "legs"),
        ("Tuesday(Shoulders)", "shoulders"),
        ("Arm Workout", "arms"),
        ("Core Training", "abs"),
        ("Full Body Circuit", "full_body"),
        ("Wednesday(Biceps)", "arms"),
        ("Quad Focus", "legs"),
    ])
    def test_muscle_group_extraction(self, preprocessor, day_header, expected_muscle):
        """Test muscle group extraction from various day header formats."""
        muscle_group = preprocessor._extract_muscle_group(day_header)
        assert muscle_group == expected_muscle

    def test_muscle_group_extraction_unknown(self, preprocessor):
        """Test muscle group extraction with unknown pattern."""
        muscle_group = preprocessor._extract_muscle_group("Random Workout")
        # Should default to full_body
        assert muscle_group == "full_body"


class TestWorkoutStyleExtraction:
    """Test workout style extraction from filenames."""

    def test_workout_style_extraction_standard(self, preprocessor):
        """Test workout style extraction from standard filename format."""
        filename = "workout_routines.xlsx - Strength Phase I.csv"
        workout_style = preprocessor._extract_workout_style(filename)

        assert workout_style == "Strength Phase I"

    def test_workout_style_extraction_complex(self, preprocessor):
        """Test workout style extraction with complex style name."""
        filename = "workout_routines.xlsx - Size Building - Advanced.csv"
        workout_style = preprocessor._extract_workout_style(filename)

        assert workout_style == "Size Building - Advanced"

    def test_workout_style_extraction_fallback(self, preprocessor):
        """Test workout style extraction fallback for non-standard filename."""
        filename = "custom_workout.csv"
        workout_style = preprocessor._extract_workout_style(filename)

        # Should fallback to filename stem
        assert workout_style == "custom_workout"


class TestDayHeaderDetection:
    """Test day/workout header detection."""

    @pytest.mark.parametrize("first_cell,expected", [
        ("Monday(Chest)", True),
        ("Day 1", True),
        ("Leg Day", True),
        ("tuesday(back)", True),
        ("Workout A", True),
        ("Bench Press", False),
        ("", False),
        ("nan", False),
        ("4", False),
    ])
    def test_is_day_header(self, preprocessor, first_cell, expected):
        """Test day header detection with various inputs."""
        row = pd.Series([first_cell, "", ""])
        is_header = preprocessor._is_day_header(row)

        assert is_header == expected


class TestDocumentCreation:
    """Test Document creation from DataFrame chunks."""

    def test_document_creation_basic(self, preprocessor):
        """Test basic document creation."""
        df = pd.DataFrame({
            "Exercise": ["Bench Press", "Squats"],
            "Sets": ["4", "5"],
            "Reps": ["8-10", "10-12"],
        })

        doc = preprocessor._create_document(
            df,
            source_file="test.csv",
            workout_style="Test Style",
            day_header="Monday(Chest)",
        )

        # Check document exists
        assert doc is not None

        # Check page_content
        assert doc.page_content
        assert isinstance(doc.page_content, str)
        assert "Bench Press" in doc.page_content

        # Check metadata
        assert doc.metadata["workout_style"] == "Test Style"
        assert doc.metadata["muscle_group"] == "chest"
        assert doc.metadata["source_file"] == "test.csv"
        assert doc.metadata["day_header"] == "Monday(Chest)"
        assert doc.metadata["num_exercises"] == 2

    def test_document_creation_empty_df(self, preprocessor):
        """Test document creation with empty DataFrame."""
        df = pd.DataFrame()

        doc = preprocessor._create_document(
            df,
            source_file="test.csv",
            workout_style="Test Style",
            day_header="Monday",
        )

        # Should return None for empty DataFrame
        assert doc is None

    def test_document_metadata_completeness(self, preprocessor):
        """Test that all required metadata fields are present."""
        df = pd.DataFrame({
            "Exercise": ["Bench Press"],
            "Sets": ["4"],
        })

        doc = preprocessor._create_document(
            df,
            source_file="test.csv",
            workout_style="Test Style",
            day_header="Day 1",
        )

        # Check all required metadata keys
        required_keys = ["workout_style", "muscle_group", "source_file", "day_header", "num_exercises"]
        for key in required_keys:
            assert key in doc.metadata
            assert doc.metadata[key] is not None


class TestChunking:
    """Test DataFrame chunking by workout days."""

    def test_chunk_by_day(self, preprocessor, sample_df_with_day_headers):
        """Test chunking DataFrame by day headers."""
        documents = preprocessor._chunk_by_day(
            sample_df_with_day_headers,
            source_file="test.csv",
            workout_style="Test Style",
        )

        # Should create 2 documents (Monday and Tuesday)
        assert len(documents) >= 2

        # Each document should have content
        for doc in documents:
            assert doc.page_content
            assert doc.metadata

    def test_chunk_no_day_headers(self, preprocessor):
        """Test chunking when no day headers are present."""
        df = pd.DataFrame({
            "Exercise": ["Bench Press", "Squats"],
            "Sets": ["4", "5"],
            "Reps": ["8-10", "10-12"],
        })

        documents = preprocessor._chunk_by_day(
            df,
            source_file="test.csv",
            workout_style="Test Style",
        )

        # Should create 1 document for entire DataFrame
        assert len(documents) == 1


class TestEndToEnd:
    """Integration tests for end-to-end preprocessing."""

    def test_end_to_end_preprocessing(self, preprocessor):
        """Test complete preprocessing pipeline."""
        # Process all files
        documents = preprocessor.process_all_files()

        # Should create documents (if CSV files exist)
        assert isinstance(documents, list)

        if documents:
            # Validate each document
            for doc in documents:
                # Check structure
                assert hasattr(doc, "page_content")
                assert hasattr(doc, "metadata")

                # Check page_content is non-empty
                assert doc.page_content
                assert isinstance(doc.page_content, str)

                # Check all metadata fields
                required_fields = ["workout_style", "muscle_group", "source_file", "day_header", "num_exercises"]
                for field in required_fields:
                    assert field in doc.metadata
                    assert doc.metadata[field] is not None

                # Check data types
                assert isinstance(doc.metadata["workout_style"], str)
                assert isinstance(doc.metadata["muscle_group"], str)
                assert isinstance(doc.metadata["source_file"], str)
                assert isinstance(doc.metadata["day_header"], str)
                assert isinstance(doc.metadata["num_exercises"], int)

                # Check muscle_group is lowercase
                assert doc.metadata["muscle_group"] == doc.metadata["muscle_group"].lower()

            # Check for unique workout styles
            workout_styles = set(doc.metadata["workout_style"] for doc in documents)
            assert len(workout_styles) > 0

            # Check for unique muscle groups
            muscle_groups = set(doc.metadata["muscle_group"] for doc in documents)
            assert len(muscle_groups) > 0

            print(f"\n✓ Created {len(documents)} documents")
            print(f"✓ Found {len(workout_styles)} unique workout styles")
            print(f"✓ Found {len(muscle_groups)} unique muscle groups: {', '.join(sorted(muscle_groups))}")

    def test_pickle_save_load(self, preprocessor, tmp_path):
        """Test saving and loading documents with pickle."""
        # Create sample document
        df = pd.DataFrame({
            "Exercise": ["Bench Press"],
            "Sets": ["4"],
        })

        doc = preprocessor._create_document(
            df,
            source_file="test.csv",
            workout_style="Test",
            day_header="Day 1",
        )

        documents = [doc]

        # Save to pickle
        output_path = tmp_path / "test_documents.pkl"
        preprocessor.save_documents(documents, str(output_path))

        # Check file exists
        assert output_path.exists()

        # Load from pickle
        loaded_docs = WorkoutPreprocessor.load_documents(str(output_path))

        # Verify loaded documents match original
        assert len(loaded_docs) == len(documents)
        assert loaded_docs[0].page_content == documents[0].page_content
        assert loaded_docs[0].metadata == documents[0].metadata


if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v"])
