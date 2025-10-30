"""Data preprocessing module for converting workout CSV files to LangChain Documents."""
import re
import pickle
from pathlib import Path
from typing import List, Optional, Dict
import pandas as pd
from langchain_core.documents import Document


class WorkoutPreprocessor:
    """Preprocessor for converting workout CSV files into LangChain Documents."""

    def __init__(self, data_dir: str = "data/raw"):
        """Initialize preprocessor.

        Args:
            data_dir: Directory containing CSV files
        """
        self.data_dir = Path(data_dir)
        self.muscle_group_keywords = {
            "chest": ["chest", "pecs", "pectoral"],
            "back": ["back", "lats", "latissimus", "row"],
            "legs": ["leg", "legs", "quad", "hamstring", "glute", "calf", "calves"],
            "shoulders": ["shoulder", "shoulders", "delts", "deltoid"],
            "arms": ["arm", "arms", "bicep", "tricep", "forearm"],
            "abs": ["abs", "core", "abdominal"],
            "full_body": ["full", "total", "whole", "circuit"],
        }

    def discover_csv_files(self) -> List[Path]:
        """Discover all CSV files in the data directory.

        Returns:
            List of CSV file paths
        """
        if not self.data_dir.exists():
            return []

        csv_files = list(self.data_dir.glob("*.csv"))
        return sorted(csv_files)

    def _find_header_row(self, df: pd.DataFrame) -> Optional[int]:
        """Find the row containing the header with 'Exercise', 'Sets', 'Reps'.

        Args:
            df: DataFrame to search

        Returns:
            Row index of header, or None if not found
        """
        header_keywords = ["exercise", "sets", "reps"]

        for idx, row in df.iterrows():
            # Convert row to lowercase strings
            row_str = row.astype(str).str.lower()

            # Check if all header keywords are present in this row
            matches = sum(1 for keyword in header_keywords
                         if any(keyword in cell for cell in row_str))

            if matches >= 2:  # At least 2 of 3 keywords found
                return idx

        return None

    def _extract_workout_style(self, filename: str) -> str:
        """Extract workout style from filename.

        Expected format: 'workout_routines.xlsx - [WORKOUT_STYLE].csv'

        Args:
            filename: Name of the CSV file

        Returns:
            Workout style string
        """
        # Pattern: workout_routines.xlsx - [WORKOUT_STYLE].csv
        match = re.search(r"workout_routines\.xlsx - (.+)\.csv", filename)
        if match:
            return match.group(1).strip()

        # Fallback: use filename without extension
        return Path(filename).stem

    def _extract_workout_category(self, workout_style: str) -> str:
        """Extract normalized workout category from style name.

        This creates a simplified category for filtering purposes.

        Args:
            workout_style: Full workout style name (e.g., "Strength Phase I")

        Returns:
            Normalized category (e.g., "strength")
        """
        style_lower = workout_style.lower()

        # Map workout styles to categories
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

    def _detect_muscle_from_exercises(self, workout_content: str) -> str:
        """Detect muscle group from exercise names in workout content.

        This is a fallback when day headers don't contain muscle keywords.

        Args:
            workout_content: The full workout content with exercise names

        Returns:
            Detected muscle group or None if no clear match
        """
        content_lower = workout_content.lower()

        # Exercise-to-muscle mapping (common exercise names)
        exercise_patterns = {
            "chest": ["bench press", "bench", "incline press", "fly", "flys", "dip", "pec", "chest press"],
            "back": ["row", "pull-up", "pullup", "pull up", "deadlift", "lat pulldown", "lat pull"],
            "legs": ["squat", "lunge", "leg press", "leg curl", "leg extension", "calf raise", "hamstring"],
            "shoulders": ["shoulder press", "lateral raise", "front raise", "overhead press", "arnold press", "delt"],
            "arms": ["curl", "tricep extension", "hammer curl", "bicep", "tricep", "preacher curl"],
            "abs": ["crunch", "plank", "sit-up", "sit up", "ab", "core", "v-up", "leg raise"],
        }

        # Count how many exercises match each muscle group
        scores = {}
        for muscle, patterns in exercise_patterns.items():
            score = sum(1 for pattern in patterns if pattern in content_lower)
            scores[muscle] = score

        # Return muscle with highest score if at least 2 matches
        if scores:
            max_muscle = max(scores, key=scores.get)
            if scores[max_muscle] >= 2:
                return max_muscle

        return None  # No clear muscle group detected

    def _extract_muscle_group(self, day_header: str, workout_content: str = "") -> str:
        """Extract muscle group from day header or workout content.

        Args:
            day_header: Header string like "Monday(Chest)" or "Day 1 - Back"
            workout_content: The workout content to analyze if header has no keywords

        Returns:
            Standardized muscle group (lowercase)
        """
        day_header_lower = day_header.lower()

        # Check each muscle group's keywords in day header
        for muscle_group, keywords in self.muscle_group_keywords.items():
            for keyword in keywords:
                if keyword in day_header_lower:
                    return muscle_group

        # Fallback: analyze exercise content if header didn't match
        if workout_content:
            detected_muscle = self._detect_muscle_from_exercises(workout_content)
            if detected_muscle:
                return detected_muscle

        # Default to "full_body" if no match
        return "full_body"

    def _is_day_header(self, row: pd.Series) -> bool:
        """Check if a row is a day/workout header.

        Day headers typically have patterns like:
        - "Monday(Chest)"
        - "Day 1 - Back"
        - "Leg Day"

        Args:
            row: DataFrame row to check

        Returns:
            True if row appears to be a day header
        """
        # Get first cell value
        first_cell = str(row.iloc[0]).strip()

        # Empty or NaN
        if not first_cell or first_cell == "nan":
            return False

        # Check for day patterns
        day_patterns = [
            r"(?i)(monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
            r"(?i)day\s*\d+",
            r"(?i)\w+\s*day",
            r"(?i)workout\s*[a-z]",
        ]

        for pattern in day_patterns:
            if re.search(pattern, first_cell):
                return True

        return False

    def _chunk_by_day(
        self, df: pd.DataFrame, source_file: str, workout_style: str
    ) -> List[Document]:
        """Split DataFrame by workout day/session into separate Documents.

        Args:
            df: DataFrame to chunk
            source_file: Source CSV filename
            workout_style: Workout style extracted from filename

        Returns:
            List of Document objects, one per workout day
        """
        documents = []
        current_chunk = []
        current_day_header = None

        for idx, row in df.iterrows():
            # Check if this is a day header
            if self._is_day_header(row):
                # Save previous chunk if exists
                if current_chunk and current_day_header:
                    doc = self._create_document(
                        pd.DataFrame(current_chunk),
                        source_file,
                        workout_style,
                        current_day_header,
                    )
                    if doc:
                        documents.append(doc)

                # Start new chunk
                current_day_header = str(row.iloc[0]).strip()
                current_chunk = []
            else:
                # Add row to current chunk if not all NaN
                if not row.isna().all():
                    current_chunk.append(row)

        # Save final chunk
        if current_chunk and current_day_header:
            doc = self._create_document(
                pd.DataFrame(current_chunk),
                source_file,
                workout_style,
                current_day_header,
            )
            if doc:
                documents.append(doc)

        # If no day headers found, treat entire DataFrame as one workout
        if not documents and len(df) > 0:
            doc = self._create_document(
                df, source_file, workout_style, "Full Workout"
            )
            if doc:
                documents.append(doc)

        return documents

    def _create_document(
        self,
        df_chunk: pd.DataFrame,
        source_file: str,
        workout_style: str,
        day_header: str,
    ) -> Optional[Document]:
        """Create a LangChain Document from a DataFrame chunk.

        Args:
            df_chunk: DataFrame chunk containing exercises
            source_file: Source CSV filename
            workout_style: Workout style
            day_header: Day/workout header

        Returns:
            Document object or None if creation fails
        """
        if df_chunk.empty:
            return None

        # Drop rows that are all NaN
        df_chunk = df_chunk.dropna(how="all")

        if df_chunk.empty:
            return None

        # Convert to markdown table
        try:
            # Reset index to avoid index column in output
            df_clean = df_chunk.reset_index(drop=True)
            markdown_table = df_clean.to_markdown(index=False)
        except Exception:
            # Fallback: simple string representation
            markdown_table = df_chunk.to_string(index=False)

        # Extract muscle group from day header AND workout content
        muscle_group = self._extract_muscle_group(day_header, markdown_table)

        # Extract workout category for filtering
        workout_category = self._extract_workout_category(workout_style)

        # Create metadata
        metadata = {
            "workout_style": workout_style,
            "workout_style_category": workout_category,
            "muscle_group": muscle_group,
            "source_file": source_file,
            "day_header": day_header,
            "num_exercises": len(df_chunk),
        }

        # Create Document
        document = Document(
            page_content=markdown_table,
            metadata=metadata,
        )

        return document

    def process_file(self, filepath: Path) -> List[Document]:
        """Process a single CSV file into Documents.

        Args:
            filepath: Path to CSV file

        Returns:
            List of Document objects
        """
        documents = []

        try:
            # Read CSV
            df = pd.read_csv(filepath)

            # Find header row
            header_row = self._find_header_row(df)

            if header_row is not None and header_row > 0:
                # Re-read with correct header
                df = pd.read_csv(filepath, header=header_row)

            # Extract workout style from filename
            workout_style = self._extract_workout_style(filepath.name)

            # Chunk by day and create documents
            documents = self._chunk_by_day(df, filepath.name, workout_style)

            print(f"✓ Processed {filepath.name}: {len(documents)} documents created")

        except Exception as e:
            print(f"✗ Error processing {filepath.name}: {e}")

        return documents

    def process_all_files(self) -> List[Document]:
        """Process all CSV files in the data directory.

        Returns:
            List of all Document objects
        """
        csv_files = self.discover_csv_files()

        if not csv_files:
            print(f"No CSV files found in {self.data_dir}")
            return []

        print(f"Found {len(csv_files)} CSV files to process\n")

        all_documents = []

        for filepath in csv_files:
            documents = self.process_file(filepath)
            all_documents.extend(documents)

        print(f"\n{'='*60}")
        print(f"Processing complete!")
        print(f"Total documents created: {len(all_documents)}")
        print(f"Files processed: {len(csv_files)}")

        # Print statistics
        self._print_statistics(all_documents)

        return all_documents

    def _print_statistics(self, documents: List[Document]):
        """Print statistics about processed documents."""
        if not documents:
            return

        # Count unique workout styles
        workout_styles = set(doc.metadata["workout_style"] for doc in documents)
        print(f"Unique workout styles: {len(workout_styles)}")

        # Count unique muscle groups
        muscle_groups = set(doc.metadata["muscle_group"] for doc in documents)
        print(f"Unique muscle groups: {len(muscle_groups)}")
        print(f"Muscle groups found: {', '.join(sorted(muscle_groups))}")

    def save_documents(self, documents: List[Document], output_path: str):
        """Save documents to pickle file.

        Args:
            documents: List of Document objects
            output_path: Path to save pickle file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "wb") as f:
            pickle.dump(documents, f)

        print(f"Documents saved to {output_path}")

    @staticmethod
    def load_documents(input_path: str) -> List[Document]:
        """Load documents from pickle file.

        Args:
            input_path: Path to pickle file

        Returns:
            List of Document objects
        """
        with open(input_path, "rb") as f:
            documents = pickle.load(f)

        print(f"Loaded {len(documents)} documents from {input_path}")
        return documents


if __name__ == "__main__":
    # Example usage
    preprocessor = WorkoutPreprocessor()
    documents = preprocessor.process_all_files()

    if documents:
        # Save to pickle
        preprocessor.save_documents(documents, "data/processed/documents.pkl")

        # Print sample document
        print(f"\n{'='*60}")
        print("Sample Document:")
        print(f"{'='*60}")
        print(f"Page Content:\n{documents[0].page_content}\n")
        print(f"Metadata:\n{documents[0].metadata}")
