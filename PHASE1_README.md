# Phase 1: Data Preprocessing - Setup Guide

This guide walks you through setting up and running Phase 1 of the AI Workout Planner project.

## Prerequisites

- Python 3.10+ (you're using Python 3.12.12 ✓)
- workout_routines.xlsx file in project root

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- pandas==2.2.3
- openpyxl==3.1.5
- langchain==0.3.12
- langchain-community==0.3.12
- langchain-core==0.3.21
- pytest==8.3.4
- black==24.10.0 (optional)
- ruff==0.8.4 (optional)

## Step 2: Extract Excel Sheets to CSV

Run the extraction script to convert the Excel file into individual CSV files:

```bash
python extract_sheets.py
```

This will:
- Read workout_routines.xlsx
- Create `data/raw/` directory if it doesn't exist
- Export each Excel sheet as a separate CSV file
- Name format: `workout_routines.xlsx - [SHEET_NAME].csv`

Expected output:
```
Found 24 sheets

✓ Extracted: Strength Phase I -> workout_routines.xlsx - Strength Phase I.csv
✓ Extracted: Size Building -> workout_routines.xlsx - Size Building.csv
...

Extraction complete: 24/24 sheets
CSV files saved to: data/raw/
```

## Step 3: Run Preprocessing

Process the CSV files into LangChain Documents:

```bash
python src/preprocessing.py
```

Or use it as a module:

```python
from src.preprocessing import WorkoutPreprocessor

preprocessor = WorkoutPreprocessor()
documents = preprocessor.process_all_files()

# Save to pickle
preprocessor.save_documents(documents, "data/processed/documents.pkl")
```

Expected output:
```
Found 24 CSV files to process

✓ Processed workout_routines.xlsx - Strength Phase I.csv: 6 documents created
✓ Processed workout_routines.xlsx - Size Building.csv: 5 documents created
...

============================================================
Processing complete!
Total documents created: 87
Files processed: 24
Unique workout styles: 24
Unique muscle groups: 7
Muscle groups found: abs, arms, back, chest, full_body, legs, shoulders

Documents saved to data/processed/documents.pkl
```

## Step 4: Run Tests

Run the complete Phase 1 test suite:

```bash
pytest tests/test_phase1_preprocessing.py -v
```

Expected tests:
- ✓ test_file_discovery
- ✓ test_file_discovery_empty_dir
- ✓ test_header_detection_with_title_rows
- ✓ test_header_detection_first_row
- ✓ test_header_detection_no_header
- ✓ test_muscle_group_extraction (9 parametrized tests)
- ✓ test_muscle_group_extraction_unknown
- ✓ test_workout_style_extraction_standard
- ✓ test_workout_style_extraction_complex
- ✓ test_workout_style_extraction_fallback
- ✓ test_is_day_header (9 parametrized tests)
- ✓ test_document_creation_basic
- ✓ test_document_creation_empty_df
- ✓ test_document_metadata_completeness
- ✓ test_chunk_by_day
- ✓ test_chunk_no_day_headers
- ✓ test_end_to_end_preprocessing
- ✓ test_pickle_save_load

All tests should pass for Phase 1 to be considered complete.

## Step 5: Validate Output

Inspect a sample document to verify quality:

```python
from src.preprocessing import WorkoutPreprocessor

# Load processed documents
documents = WorkoutPreprocessor.load_documents("data/processed/documents.pkl")

# Print sample
print(f"Total documents: {len(documents)}")
print(f"\nSample Document:")
print(f"Page Content:\n{documents[0].page_content}\n")
print(f"Metadata:\n{documents[0].metadata}")
```

Expected metadata structure:
```python
{
    'workout_style': 'Strength Phase I',
    'muscle_group': 'chest',
    'source_file': 'workout_routines.xlsx - Strength Phase I.csv',
    'day_header': 'Monday(Chest)',
    'num_exercises': 6
}
```

## Success Criteria

Phase 1 is complete when:

- ✅ All dependencies installed
- ✅ Excel sheets extracted to CSV files in `data/raw/`
- ✅ All CSV files processed without errors
- ✅ Documents have complete metadata (all 5 required fields)
- ✅ Page content contains properly formatted markdown tables
- ✅ All tests pass (`pytest tests/test_phase1_preprocessing.py -v`)
- ✅ Pickle file created: `data/processed/documents.pkl`
- ✅ Manual inspection confirms quality

## Troubleshooting

### ModuleNotFoundError
If you get `ModuleNotFoundError: No module named 'pandas'`, run:
```bash
pip install -r requirements.txt
```

### No CSV files found
If preprocessing reports "No CSV files found in data/raw", run:
```bash
python extract_sheets.py
```

### Tests fail with import errors
Make sure you're running from the project root directory:
```bash
cd /Users/mdsweatt/Documents/Pycharm_Projects/Workout_Chat_Bot
pytest tests/test_phase1_preprocessing.py -v
```

### Header detection issues
If workouts aren't being parsed correctly, check the CSV files manually. The preprocessor looks for rows containing "Exercise", "Sets", and "Reps".

## Next Steps

Once Phase 1 is complete, proceed to:
- **Phase 2:** RAG Pipeline (ChromaDB vector store)
- **Phase 3:** LangGraph Workflow
- **Phase 4:** Streamlit UI
- **Phase 5:** Deployment

## File Structure

After Phase 1 completion:

```
Workout_Chat_Bot/
├── src/
│   ├── __init__.py
│   └── preprocessing.py           # WorkoutPreprocessor class
├── data/
│   ├── raw/
│   │   └── *.csv                  # Extracted CSV files (~24 files)
│   └── processed/
│       └── documents.pkl          # Serialized Documents
├── tests/
│   ├── __init__.py
│   └── test_phase1_preprocessing.py
├── extract_sheets.py              # Excel extraction utility
├── requirements.txt
├── .gitignore
└── PHASE1_README.md              # This file
```
