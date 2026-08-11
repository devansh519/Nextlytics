from backend.app.llm.analyst import analyst


DATASET_ID = "f9d80989-5819-4795-88f6-5c97fb37ea6c"

state = analyst.analyze_with_state(
    user_query="Show me monthly revenue.",
    dataset_id=DATASET_ID,
)

print("\n--- RESPONSE ---")
print(state.final_response)

print("\n--- TOOL HISTORY ---")
print(state.tool_history)

print("\n--- ANALYTICS RESULTS ---")
print(len(state.analytics_results))

print("\n--- CHARTS ---")
print(len(state.charts))