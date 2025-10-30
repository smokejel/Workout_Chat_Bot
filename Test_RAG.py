from src.rag import WorkoutRAG
from dotenv import load_dotenv
load_dotenv()

rag = WorkoutRAG()
rag.load_vectorstore()

# Test category filtering
results = rag.retrieve_with_filters(
    query="incline",
    muscle_group="chest",
    # workout_style="Strength",
    k=5
  )

for i, doc in enumerate(results, 1):
      print(f"\n{'='*60}")
      print(f"Document {i}:")
      print(f"{'='*60}")

      # Print metadata
      print(f"Muscle Group: {doc.metadata['muscle_group']}")
      print(f"Workout Style: {doc.metadata['workout_style']}")
      print(f"Category: {doc.metadata['workout_style_category']}")
      print(f"Day: {doc.metadata['day_header']}")
      print(f"Exercises: {doc.metadata['num_exercises']}")

      # Print workout content (markdown table)
      print(f"\nWorkout Content:")
      print(doc.page_content)