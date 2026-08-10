from backend.app.llm.analyst import analyst


response = analyst.analyze(
    user_query="Which region generated the highest total profit?",
    dataset_id="8ee2591b-418d-486a-bae7-b50c0809003a",
)

print("\n--- ANALYST RESPONSE ---")
print(response)