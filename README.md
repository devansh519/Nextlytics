# Nexlytics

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

---

# Live Demo

https://nextlytics.onrender.com

## API

https://nextlytics-backend.onrender.com

## Swagger Documentation

https://nextlytics-backend.onrender.com/docs

---

## Overview

Nexlytics is an AI-powered data analytics agent that converts natural-language questions into executable analytical workflows.

Instead of manually writing pandas code, SQL queries, or plotting scripts, a user can ask:

```
"What is the average profit?"
```

or

```
"Show me the top 5 regions by revenue."
```

Nexlytics determines the required operations, executes them against the dataset, optionally generates a visualization, and returns a grounded answer based on the actual analytical results.

---

## High-Level Flow

```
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
```

---

## Why Nexlytics?

Traditional data analysis often requires users to know SQL, Python, pandas, or a BI tool. Nexlytics provides a natural-language interface while keeping the analytical execution structured and observable.

The system separates concerns across five key stages:

- **Planning** — deciding what analytical operations are required
- **Execution** — running deterministic analytics tools
- **Analysis** — interpreting the resulting data
- **Presentation** — generating the final answer and visualization
- **Evaluation** — measuring system behavior and answer quality

This makes the system easier to test, debug, and evolve than a single LLM prompt that directly generates arbitrary code.

---

## Key Features

### Natural-Language Analytics
Ask questions about datasets without manually writing analytical code.

### Structured Planning
The planner converts a natural-language request into an explicit analytical plan containing operations, columns, grouping, aggregation, filtering, ranking, and visualization requirements.

### Analytics Operations
V1 supports workflows around:

- Descriptive statistics
- Aggregation
- Grouping
- Filtering
- Ranking
- Trend analysis
- Multi-operation analysis
- Visualization

The agent can determine when a chart is useful and return visualization metadata alongside the analytical result.

### Grounded Answers
Final responses are generated from executed analytics results rather than relying only on the LLM's prior knowledge.

### Runtime Observability
Each execution exposes detailed metrics:

- LLM calls
- Tool calls
- Iterations
- Retries
- Errors
- Latency
- Input/Output tokens
- Total tokens

### Evaluation Framework
Nexlytics includes:

- Deterministic evaluation
- Live evaluation
- Runtime metrics
- RAGAS evaluation
- JSON evaluation reports
- Automated tests

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.12+ |
| Agent orchestration | LangGraph |
| LLM provider | Groq |
| API | FastAPI |
| Validation | Pydantic |
| Data processing | Pandas, NumPy |
| Spreadsheet support | OpenPyXL |
| Evaluation | Pytest, RAGAS |
| Embeddings | Sentence Transformers |
| Dependency management | uv |
| Version control | Git / GitHub |

---

## Architecture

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

---

## Observability

Nexlytics includes runtime tracing to make agent behavior measurable. A trace can contain:

```json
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
```

This enables analysis of:

- Agent latency
- LLM usage
- Tool usage
- Retry behavior
- Runtime failures
- Token consumption

---

## Evaluation

Evaluation is treated as a first-class part of V1 rather than something added after development.

### V1 Results

**Evaluation Coverage:**
- Live evaluation: 30 cases
- RAGAS unit tests: 9/9 passing

**V1 Performance Metrics:**
- Answer Relevancy: 0.7598
- Faithfulness: 0.9722
- Average evaluated RAGAS score: 0.7776

**Known V1 Limitation:**

Full RAGAS evaluation is currently constrained by the evaluator provider's token-per-minute and token-per-day limits, along with occasional structured-output validation failures. The RAGAS integration and evaluation harness are functional, while evaluation robustness and complete 30-case coverage are planned for V2.

### Automated Tests

The final V1 test suite: **156 passed**

Run:
```bash
uv run pytest -q
```

### Live Evaluation

Nexlytics includes a 30-case live evaluation dataset covering:

- describe
- aggregate
- filter
- rank
- trend
- multi-operation

Run:
```bash
uv run python -m backend.evaluation.live_runner --limit 30
```

**V1 Results:**
- Executed: 30
- Succeeded: 17
- Failed: 13

The 13 failures occurred after the Groq organization reached its external daily token limit of 200,000 tokens.

The evaluation infrastructure itself continued executing correctly and recorded the provider errors in the evaluation report.

**Report Location:** `backend/evaluation/reports/live_results.json`

### RAGAS Evaluation

RAGAS 0.4.3 is integrated for:

- Answer Relevancy
- Faithfulness
- Factual Correctness (when reference answers are available)

**RAGAS Unit Tests:** 9 passed

Run unit tests:
```bash
uv run pytest backend/tests/test_evaluation_ragas.py -q
```

Run evaluation:
```bash
uv run python -m backend.evaluation.ragas_runner --limit 3
```

**Report Location:** `backend/evaluation/reports/ragas_results.json`

V1 intentionally stops short of claiming complete 30-case RAGAS coverage because evaluator requests can encounter provider token limits and structured-output validation failures.

---

## Project Structure

```
nextlytics/
│
├── backend/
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
```

---

## Getting Started

### Prerequisites

You'll need:

- Python 3.12 or higher
- uv (package manager)
- A Groq API key

### Installation

1. Clone the repository:
```bash
git clone https://github.com/devansh519/Nextlytics.git
cd Nextlytics
```

2. Install dependencies:
```bash
uv sync
```

3. Create a `.env` file in the root directory:
```
GROQ_API_KEY=your_groq_api_key
```

**Note:** Never commit `.env` or API credentials to version control.

### Development

**Run tests:**
```bash
uv run pytest -q
```

**Run the live evaluator (limited):**
```bash
uv run python -m backend.evaluation.live_runner --limit 3
```

**Run the complete live evaluation dataset:**
```bash
uv run python -m backend.evaluation.live_runner --limit 30
```

**Run RAGAS evaluation:**
```bash
uv run python -m backend.evaluation.ragas_runner --limit 3
```

---

## V1 Release Status

| Component | Status |
|-----------|--------|
| Core analytics agent | Complete |
| LangGraph orchestration | Complete |
| Structured planning | Complete |
| Analytics tools | Complete |
| Visualization flow | Complete |
| Runtime observability | Complete |
| Deterministic evaluation | Complete |
| Live evaluation framework | Complete |
| RAGAS integration | Complete |
| RAGAS unit tests | Complete (9/9) |
| Full automated test suite | Complete (156/156) |
| V1 release | Complete |

---

## V1 Limitations

The main limitation in V1 is evaluation scalability.

The live evaluation depends on external LLM provider quotas. The final 30-case run reached the Groq daily token limit after 17 successful cases.

RAGAS evaluation can similarly encounter:

- Provider token limits
- Structured-output validation failures
- Larger evaluator prompts
- Missing reference answers for Factual Correctness

These are deliberately deferred to V2 rather than delaying the V1 release.

---

## V2 Roadmap

### Evaluation Reliability

- Token-aware request budgeting
- Context reduction
- Rate-limit-aware batching
- Exponential backoff
- Structured-output retries
- Evaluation checkpointing

### Evaluation Quality

- Add reference answers to more test cases
- Expand Factual Correctness coverage
- Analyze low-scoring cases
- Add evaluation thresholds
- Add regression testing against previous releases

### Productionization

- Production API deployment
- Authentication
- Persistent dataset storage
- Containerized deployment
- CI/CD
- Monitoring and alerting
