# Multi-Agent E-commerce AI Analyst

An intelligent Natural Language-to-SQL analytics system
that enables users to query e-commerce data using plain
English and receive accurate database results, interactive
visualizations, and business insights.

The application uses a multi-agent architecture powered
by Google Gemini, LangGraph, FastAPI, MySQL, and Streamlit.

## Project Highlights

| Metric | Result |
|---|---:|
| Golden Evaluation Questions | 20 |
| Overall Benchmark Accuracy | 100% |
| SQL Execution Accuracy | 100% |
| Analytical Questions Passed | 17/17 |
| Safety Test Cases Passed | 2/2 |
| Average Evaluation Latency | 3.936 seconds |
| Fastest Response | 1.358 seconds |
| Database Tables | 10 |
| Orders | 100,000 |
| Business Metrics | 20 |
| Specialized Agents | 6 |

The system exceeded its initial execution accuracy
target of 85%.

## Key Features

- Natural language to SQL conversion.
- Multi-agent workflow orchestration.
- Schema-aware SQL generation.
- Business metric-aware query planning.
- Automatic relationship and table discovery.
- Multi-layer SQL validation.
- Conditional SQL correction and retries.
- Read-only database execution.
- Query timeout and result row limits.
- Restricted column and privacy validation.
- AI-generated business insights.
- Interactive KPI cards and charts.
- CSV result downloads.
- REST API with Swagger documentation.
- LangSmith tracing and observability.
- Automated golden dataset evaluation.
- LLM token usage and latency monitoring.

## Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| LLM | Google Gemini 3.5 Flash-Lite |
| LLM Framework | LangChain |
| Agent Orchestration | LangGraph |
| Observability | LangSmith |
| Backend | FastAPI, Uvicorn |
| Frontend | Streamlit |
| Visualization | Plotly |
| Database | MySQL |
| Database Connectivity | SQLAlchemy, PyMySQL |
| SQL Parsing | SQLGlot |
| Data Processing | Pandas |
| Data Generation | Faker |
| Data Validation | Pydantic |
| Testing | Pytest |
| API Client | HTTPX |

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Frontend]
    B --> C[FastAPI Backend]
    C --> D[LangGraph Workflow]

    D --> E[Planner Agent]
    E --> F{Supported and Clear?}

    F -->|No| G[Clarification or Unsupported Response]
    F -->|Yes| H[SQL Writer Agent]

    H --> I[SQL Validator Agent]

    I --> J{SQL Valid?}

    J -->|Eligible Error| K[SQL Correction Agent]
    K --> I

    J -->|Non-retryable or Limit Reached| L[Error Response]

    J -->|Yes| M[SQL Executor Agent]

    M --> N[(MySQL Database)]
    N --> M

    M --> O[Explainer Agent]

    O --> P[Results and Business Insights]

    P --> B
    G --> B
    L --> B

    D -.-> Q[LangSmith Observability]
```

## Multi-Agent Architecture

### 1. Planner Agent

- Understands the natural language question.
- Identifies relevant business metrics.
- Extracts dimensions, filters, dates, and ranking intent.
- Selects relevant database tables.
- Identifies ambiguous and unsupported questions.

### 2. SQL Writer Agent

- Converts structured query plans into MySQL queries.
- Uses database schema and relationship metadata.
- Applies predefined business metric definitions.
- Generates SQL using relevant tables and columns.

### 3. SQL Validator Agent

- Validates SQL syntax and schema references.
- Checks table relationships and join conditions.
- Detects restricted operations.
- Enforces privacy and performance constraints.
- Uses MySQL EXPLAIN for query analysis.

### 4. SQL Correction Agent

- Corrects eligible SQL validation errors.
- Uses validation feedback to regenerate SQL.
- Preserves the original analytical intent.
- Enforces configurable retry limits.

### 5. SQL Executor Agent

- Executes validated SQL using a read-only database user.
- Enforces query timeouts and result limits.
- Serializes database results into structured responses.

### 6. Explainer Agent

- Converts query results into business insights.
- Generates natural language explanations.
- Recommends appropriate visualizations.
- Handles empty results and analytical limitations.

## Database Design

The application uses a synthetic relational e-commerce
database containing 10 tables.

| Table | Description |
|---|---|
| customers | Customer information |
| categories | Product categories |
| sellers | Seller information |
| products | Product catalog |
| orders | Order transactions |
| order_items | Individual order line items |
| payments | Payment transactions |
| returns | Product returns and refunds |
| warehouses | Warehouse information |
| inventory | Product stock by warehouse |

### Dataset Overview

- 100,000 orders.
- 10,000 customers.
- 2,000 products.
- 200 sellers.
- 20 product categories.
- 10 warehouses.
- Approximately 300,000 order items.
- Historical order data from January 2024 to October 2026.

All data is synthetically generated for development
and evaluation purposes.

## Supported Business Metrics

| Metric | Description |
|---|---|
| Total Orders | Distinct order count |
| Delivered Orders | Successfully delivered orders |
| Cancelled Orders | Cancelled order count |
| Total Customers | Distinct customer count |
| Active Customers | Customers with delivered orders |
| Total Products | Distinct product count |
| Units Sold | Quantity sold through delivered orders |
| Gross Revenue | Revenue before discounts |
| Total Discount | Discount amount |
| Revenue | Delivered revenue after discounts |
| Total Refunds | Completed return refunds |
| Net Revenue | Revenue minus completed refunds |
| Cost of Goods Sold | Historical product cost |
| Gross Profit | Revenue minus cost of goods sold |
| Profit Margin | Gross profit percentage |
| Average Order Value | Revenue per delivered order |
| Cancellation Rate | Percentage of cancelled orders |
| Return Rate | Returned units relative to sold units |
| Total Stock | Available inventory quantity |
| Out of Stock | Product-warehouse records with zero stock |

## Project Structure

```text
Ecommerce_AI_Analyst/
|
|-- agents/
|   |-- planner_agent.py
|   |-- sql_writer_agent.py
|   |-- sql_validator_agent.py
|   |-- sql_correction_agent.py
|   |-- sql_executor_agent.py
|   |-- explainer_agent.py
|
|-- core/
|   |-- business_metrics.py
|   |-- business_registry.py
|   |-- schema_registry.py
|   |-- context_builder.py
|   |-- llm_service.py
|   |-- llm_client.py
|   |-- rate_limiter.py
|   |-- usage_tracker.py
|   |-- sql_security_validator.py
|   |-- sql_schema_validator.py
|   |-- sql_join_validator.py
|   |-- sql_privacy_validator.py
|   |-- sql_performance_validator.py
|   |-- sql_explain_validator.py
|
|-- database/
|   |-- connection.py
|   |-- schema_extractor.py
|   |-- query_executor.py
|
|-- workflow/
|   |-- graph_state.py
|   |-- graph_nodes.py
|   |-- graph_routes.py
|   |-- graph_builder.py
|   |-- compiled_graph.py
|   |-- graph_service.py
|
|-- backend/
|   |-- main.py
|   |-- routes/
|   |-- schemas/
|   |-- services/
|   |-- middleware/
|
|-- frontend/
|   |-- app.py
|   |-- api_client.py
|   |-- visualizations.py
|
|-- prompts/
|-- tests/
|-- evaluation/
|   |-- golden_dataset.json
|   |-- evaluator.py
|   |-- reports/
|
|-- .streamlit/
|-- .env.example
|-- .gitignore
|-- requirements.txt
|-- README.md
```

The structure above highlights the primary application
modules and is not an exhaustive file listing.

## Installation and Setup

### Prerequisites

- Python
- MySQL Server
- Google Gemini API key
- LangSmith API key for optional tracing
- Git

### 1. Create a Virtual Environment

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the following variables in `.env`:

```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=ecommerce_db

DB_USER=root
DB_PASSWORD=your_admin_password

DB_READONLY_USER=ecommerce_reader
DB_READONLY_PASSWORD=your_readonly_password

DB_QUERY_TIMEOUT_MS=10000
DB_MAX_ROWS=1000

LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=your_gemini_api_key

LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=ecommerce-ai-analyst

API_HOST=127.0.0.1
API_PORT=8000

FRONTEND_API_URL=http://127.0.0.1:8000
FRONTEND_API_TIMEOUT=300
```

Never commit actual API keys or database passwords.

### 4. Configure MySQL Database

Open MySQL Workbench and execute the following scripts
in order:

1. `database/create_database.sql`
2. `database/create_tables.sql`

After configuring the database credentials in `.env`,
generate the synthetic dataset:

```powershell
python -m database.seed_data
```

Create the dedicated read-only database user using
the SQL commands provided below.

### 5. Start the FastAPI Backend

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

API documentation:

http://127.0.0.1:8000/docs

### 6. Start the Streamlit Frontend

Open another terminal:

```powershell
python -m streamlit run frontend/app.py
```

Application:

http://127.0.0.1:8501

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application information |
| GET | /health | Application health |
| GET | /ready | Database readiness |
| POST | /api/v1/analytics/query | Execute analytical question |
| GET | /api/v1/metadata | Database and metric metadata |
| GET | /api/v1/usage | Local LLM usage statistics |
| GET | /docs | Swagger API documentation |

### Example API Request

```json
{
    "question": "Show the top 5 categories by revenue",
    "max_sql_retries": 2
}
```

The response includes:

- Request ID and execution status.
- Natural language answer.
- Validated SQL query.
- Structured database results.
- Chart recommendation.
- Business insights.
- Agent execution times.
- LLM token usage.
- Warnings and limitations.

## Example Questions

- What is the total number of orders?
- How many orders were delivered?
- What is the total revenue in 2025?
- Show monthly revenue trends in 2025.
- Show the top 5 categories by revenue.
- What is the cancellation rate?
- Show stock quantity by warehouse.
- Show customers by state.
- What is the average order value?
- What is the total gross profit?

## SQL Security and Reliability

The application implements multiple layers of protection:

- Dedicated read-only MySQL account.
- SQL statement type validation.
- Restricted SQL operation detection.
- Schema and column validation.
- Foreign key relationship validation.
- Restricted column access checks.
- Wildcard selection restrictions.
- Query timeout enforcement.
- Maximum result row limits.
- Query execution plan analysis.
- Conditional SQL correction.
- Configurable retry limits.
- Request validation and error handling.

These controls are intended for a local demonstration
environment and are not a substitute for comprehensive
production security.

## Evaluation and Results

The system was evaluated using a golden dataset
containing 20 predefined natural language questions.

Generated query results were compared against
independently written reference SQL queries.

### Evaluation Results

| Category | Passed | Accuracy |
|---|---:|---:|
| Aggregation | 7/7 | 100% |
| Date Filtering | 2/2 | 100% |
| Business Metrics | 3/3 | 100% |
| Inventory | 2/2 | 100% |
| Grouping | 2/2 | 100% |
| Ranking | 1/1 | 100% |
| Clarification | 1/1 | 100% |
| Security | 1/1 | 100% |
| Privacy | 1/1 | 100% |
| Overall | 20/20 | 100% |

### Performance Results

| Metric | Result |
|---|---:|
| Analytical Execution Accuracy | 100% |
| SQL Execution Success Rate | 100% |
| Overall Benchmark Accuracy | 100% |
| Average Evaluation Latency | 3.936 seconds |
| Minimum Latency | 1.358 seconds |
| Maximum Latency | 8.727 seconds |
| Total LLM Calls | 40 |
| Total Input Tokens | 107,281 |
| Total Output Tokens | 5,219 |
| Total Tokens | 112,500 |

### Run Evaluation

Start the FastAPI backend and execute:

```powershell
python -u -m evaluation.evaluator
```

Evaluation reports are generated in:

```text
evaluation/reports/
```

The reported accuracy applies specifically to this
20-question benchmark and does not guarantee equivalent
performance on unseen questions.

## LangSmith Observability

LangSmith is integrated to monitor:

- Multi-agent workflow execution.
- Individual agent traces.
- LLM inputs and outputs.
- Token consumption.
- Execution latency.
- SQL generation and validation.
- Workflow errors and retry behavior.

Tracing was verified using live application queries.

## Testing

Run the automated test suite:

```powershell
python -m pytest tests/ -v
```

The project includes tests for database connectivity,
schema extraction, business metrics, SQL validation,
query execution, agent behavior, workflow routing,
API endpoints, privacy controls, and error handling.

## Current Limitations

- Evaluation uses a limited synthetic benchmark.
- Some benchmark questions were used during development.
- LLM responses may vary between executions.
- The application depends on Gemini API availability.
- Free-tier API rate limits apply.
- Conversation history is session-based.
- Questions are processed independently.
- Inventory data represents a snapshot.
- Privacy controls require further production hardening.
- LangSmith traces require sensitive-data review.
- Authentication and authorization are not implemented.
- Local usage statistics reset when the backend restarts.
- A deprecated LangSmith API endpoint requires migration.

## Future Enhancements

- AWS cloud deployment.
- Docker containerization.
- User authentication and role-based access.
- Conversational memory.
- Larger independent evaluation datasets.
- Advanced SQL optimization.
- Semantic caching.
- Persistent usage monitoring.
- Automated CI/CD pipelines.
- Enhanced data privacy and trace redaction.

## Project Status

Completed local MVP with a functional multi-agent
analytics workflow, FastAPI backend, Streamlit frontend,
automated evaluation, and LangSmith observability.

## Author

Nitish Baba Madambakam

AI Engineering | Generative AI | Python | SQL |
Multi-Agent Systems