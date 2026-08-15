Nexlytics

<p align="center">
  <b>AI-Native Data Analytics Agent</b><br>
  Ask questions about your data in natural language and get grounded analytics, insights, and visualizations.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/LangGraph-Agent-1C3C3C?style=flat-square" alt="LangGraph">
  <img src="https://img.shields.io/badge/Groq-LLM-F55036?style=flat-square" alt="Groq">
  <img src="https://img.shields.io/badge/RAGAS-0.4.3-6B4FBB?style=flat-square" alt="RAGAS">
  <img src="https://img.shields.io/badge/Tests-156%20passed-2EA44F?style=flat-square" alt="Tests">
</p>

What is Nexlytics?

Nexlytics is an AI-powered data analytics agent that converts natural-language questions into executable analytical workflows.

Instead of manually writing pandas code, SQL queries, or plotting scripts, a user can ask:

"What is the average profit?"

or

"Show me the top 5 regions by revenue."

Nexlytics determines the required operations, executes them against the dataset, optionally generates a visualization, and returns a grounded answer based on the actual analytical results.

High-level flow

┌─────────────────┐
│   User Query    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│     Planner     │
│ Structured Plan │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│      LangGraph Agent    │
│   Reason → Tool → Check │
└────────────┬────────────┘
             │
      ┌──────┴──────┐
      ▼             ▼
┌───────────┐ ┌──────────────┐
│ Analytics │ │ Visualization│
│   Tools   │ │    Tools     │
└─────┬─────┘ └──────┬───────┘
      │               │
      └───────┬───────┘
              ▼
       ┌─────────────┐
       │   Analyst   │
       │     LLM     │
       └──────┬──────┘
              │
              ▼
       ┌─────────────┐
       │ Final Answer│
       └─────────────┘

Why Nexlytics?

Traditional data analysis often requires users to know SQL, Python, pandas, or a BI tool.

Nexlytics provides a natural-language interface while keeping the analytical execution structured and observable.

The system separates:

Planning — deciding what analytical operations are required

Execution — running deterministic analytics tools

Analysis — interpreting the resulting data

Presentation — generating the final answer and visualization

Evaluation — measuring system behavior and answer quality

This makes the system easier to test, debug, and evolve than a single LLM prompt that directly generates arbitrary code.

Features

Natural-language analytics

Ask questions about datasets without manually writing analytical code.

Structured planning

The planner converts a natural-language request into an explicit analytical plan containing operations, columns, grouping, aggregation, filtering, ranking, and visualization requirements.

Analytics operations

V1 supports workflows around:

Descriptive statistics

Aggregation

Grouping

Filtering

Ranking

Trend analysis

Multi-operation analysis

Visualization

The agent can determine when a chart is useful and return visualization metadata alongside the analytical result.

Grounded answers

Final responses are generated from executed analytics results rather than relying only on the LLM's prior knowledge.

Runtime observability

Each execution can expose:

LLM calls

Tool calls

Iterations

Retries

Errors

Latency

Input tokens

Output tokens

Total tokens

Evaluation framework

Nexlytics includes:

Deterministic evaluation

Live evaluation

Runtime metrics

RAGAS evaluation

JSON evaluation reports

Automated tests

Tech Stack

Layer

Technology

Language

Python 3.12+

Agent orchestration

LangGraph

LLM provider

Groq

API

FastAPI

Validation

Pydantic

Data processing

Pandas, NumPy

Spreadsheet support

OpenPyXL

Evaluation

Pytest, RAGAS

Embeddings

Sentence Transformers

Dependency management

uv

Version control

Git / GitHub

Architecture

Nexlytics follows a planner → executor → analyst architecture.

                        ┌─────────────────────┐
                        │     User Query      │
                        └──────────┬──────────┘
                                   │
                                   ▼
                        ┌─────────────────────┐
                        │       Planner       │
                        │                     │
                        │ Query → Plan        │
                        └──────────┬──────────┘
                                   │
                                   ▼
                        ┌─────────────────────┐
                        │      LangGraph      │
                        │    Agent Runtime    │
                        └──────────┬──────────┘
                                   │
             ┌─────────────────────┼─────────────────────┐
             │                     │                     │
             ▼                     ▼                     ▼
      ┌─────────────┐      ┌─────────────┐      ┌─────────────┐
      │  Describe   │      │  Aggregate  │      │   Filter    │
      │    Data     │      │    Data     │      │    Data     │
      └─────────────┘      └─────────────┘      └─────────────┘
             │                     │                     │
             └─────────────────────┼─────────────────────┘
                                   │
                          ┌────────▼────────┐
                          │ Analytics Result│
                          └────────┬────────┘
                                   │
                                   ▼
                          ┌────────────────┐
                          │     Analyst    │
                          │      LLM       │
                          └───────┬────────┘
                                  │
                                  ▼
                          ┌────────────────┐
                          │ Grounded Answer│
                          └────────────────┘

Observability

Nexlytics includes runtime tracing to make agent behavior measurable.

A trace can contain:

{
  "latency_ms": 2057.75,
  "llm_calls": 2,
  "tool_calls": 1,
  "retries": 0,
  "iterations": 3,
  "input_tokens": 1289,
  "output_tokens": 512,
  "total_tokens": 1801,
  "errors": 0
}

This makes it possible to analyze:

Agent latency

LLM usage

Tool usage

Retry behavior

Runtime failures

Token consumption

Evaluation

Evaluation was treated as a first-class part of V1 rather than something added after development.

Automated tests

The final V1 test suite:

156 passed

Run:

uv run pytest -q

Live evaluation

Nexlytics includes a 30-case live evaluation dataset covering:

describe
aggregate
filter
rank
trend
multi-operation

Run:

uv run python -m backend.evaluation.live_runner --limit 30

The final V1 run produced:

Executed: 30
Succeeded: 17
Failed: 13

The 13 failures occurred after the Groq organization reached its external daily token limit of 200,000 tokens.

The evaluation infrastructure itself continued executing correctly and recorded the provider errors in the evaluation report.

Report:

backend/evaluation/reports/live_results.json

RAGAS

RAGAS 0.4.3 is integrated for:

Answer Relevancy

Faithfulness

Factual Correctness when reference answers are available

RAGAS unit tests:

9 passed

Run:

uv run pytest backend/tests/test_evaluation_ragas.py -q

RAGAS evaluation:

uv run python -m backend.evaluation.ragas_runner --limit 3

Report:

backend/evaluation/reports/ragas_results.json

V1 intentionally stops short of claiming complete 30-case RAGAS coverage because evaluator requests can encounter provider token limits and structured-output validation failures.

Project Structure

nextlytics/
│
├── backend/
│   │
│   ├── app/
│   │   └── llm/
│   │       ├── graph/
│   │       │   └── nodes.py
│   │       ├── analyst.py
│   │       ├── planner.py
│   │       ├── provider.py
│   │       └── state.py
│   │
│   ├── evaluation/
│   │   ├── deterministic.py
│   │   ├── live_runner.py
│   │   ├── ragas.py
│   │   ├── ragas_runner.py
│   │   ├── report.py
│   │   └── runner.py
│   │
│   ├── observability/
│   │
│   └── tests/
│
├── pyproject.toml
├── uv.lock
└── README.md

Getting Started

Prerequisites

Install:

Python 3.12+

uv

A Groq API key

Clone

git clone https://github.com/devansh519/Nextlytics.git
cd Nextlytics

Install dependencies

uv sync

Environment

Create a .env file:

GROQ_API_KEY=your_groq_api_key

Never commit .env or API credentials.

Development

Run tests

uv run pytest -q

Run the live evaluator

uv run python -m backend.evaluation.live_runner --limit 3

For the complete evaluation dataset:

uv run python -m backend.evaluation.live_runner --limit 30

Run RAGAS

uv run python -m backend.evaluation.ragas_runner --limit 3

V1 Release Status

Component

Status

Core analytics agent

✅

LangGraph orchestration

✅

Structured planning

✅

Analytics tools

✅

Visualization flow

✅

Runtime observability

✅

Deterministic evaluation

✅

Live evaluation framework

✅

RAGAS integration

✅

RAGAS unit tests

✅ 9/9

Full automated test suite

✅ 156/156

V1 release

✅

V1 Limitations

The main limitation in V1 is evaluation scalability.

The live evaluation depends on external LLM provider quotas. The final 30-case run reached the Groq daily token limit after 17 successful cases.

RAGAS evaluation can similarly encounter:

Provider token limits

Structured-output validation failures

Larger evaluator prompts

Missing reference answers for Factual Correctness

These are deliberately deferred to V2 rather than delaying the V1 release.

V2 Roadmap

Evaluation Reliability

Token-aware request budgeting

Context reduction

Rate-limit-aware batching

Exponential backoff

Structured-output retries

Evaluation checkpointing

Evaluation Quality

Add reference answers to more test cases

Expand Factual Correctness coverage

Analyze low-scoring cases

Add evaluation thresholds

Add regression testing against previous releases

Productionization

Production API deployment

Authentication

Persistent dataset storage

Containerized deployment

CI/CD

Monitoring and alerting