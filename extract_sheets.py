"""Utility script to extract Excel sheets to individual CSV files."""
import pandas as pd
from pathlib import Path

def extract_excel_sheets_to_csv():
    """Extract all sheets from workout_routines.xlsx to data/raw/ as CSV files."""
    excel_file = Path("workout_routines.xlsx")
    output_dir = Path("data/raw")

    if not excel_file.exists():
        print(f"Error: {excel_file} not found!")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Reading Excel file: {excel_file}")
    excel_data = pd.ExcelFile(excel_file)

    print(f"Found {len(excel_data.sheet_names)} sheets\n")

    extracted_count = 0
    for sheet_name in excel_data.sheet_names:
        try:
            # Read sheet
            df = pd.read_excel(excel_data, sheet_name=sheet_name)

            # Create output filename: "workout_routines.xlsx - [SHEET_NAME].csv"
            output_filename = f"workout_routines.xlsx - {sheet_name}.csv"
            output_path = output_dir / output_filename

            # Save to CSV
            df.to_csv(output_path, index=False)

            print(f"✓ Extracted: {sheet_name} -> {output_filename}")
            extracted_count += 1

        except Exception as e:
            print(f"✗ Failed to extract {sheet_name}: {e}")

    print(f"\n{'='*60}")
    print(f"Extraction complete: {extracted_count}/{len(excel_data.sheet_names)} sheets")
    print(f"CSV files saved to: {output_dir.absolute()}")

    return extracted_count

if __name__ == "__main__":
    extract_excel_sheets_to_csv()
