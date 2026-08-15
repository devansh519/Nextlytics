# Nexlytics

> AI-native data analytics agent that turns natural-language questions into validated analytics, visualizations, and grounded answers.

## Overview

Nexlytics is a LangGraph-based analytics agent that lets users query tabular datasets using natural language.

Instead of writing pandas code or SQL, Nexlytics interprets a question, plans the required analytics operations, executes the appropriate tools, generates visualizations when useful, and produces a grounded natural-language response.

### Core Flow

```text
User Question
      ↓
   Planner
      ↓
 LangGraph Agent
      ↓
 Analytics Tools
      ↓
 Results / Charts
      ↓
 Analyst / LLM
      ↓
 Grounded Final Answer