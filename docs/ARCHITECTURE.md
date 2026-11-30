# E-commerce AI Analyst — Technical Architecture

## 1. Architecture Overview

The application follows a modular, multi-agent architecture
that separates natural language understanding, SQL generation,
validation, execution, and business explanation.

The workflow is orchestrated using LangGraph, with FastAPI
providing backend services and Streamlit providing the
user interface.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit UI]
    B --> C[FastAPI REST API]
    C --> D[Analytics Service]
    D --> E[LangGraph Orchestrator]

    E --> F[Multi-Agent Workflow]

    F --> G[Gemini LLM]
    F --> H[Schema Registry]
    F --> I[Business Metric Registry]
    F --> J[SQL Validation Engine]
    F --> K[(MySQL Database)]

    E -.-> L[LangSmith Tracing]

    F --> M[Structured Analytics Response]
    M --> C
    C --> B
```

## 3. Agent Workflow

```mermaid
flowchart TD
    A[START] --> B[Planner Agent]

    B --> C{Question Valid?}

    C -->|Ambiguous| D[Clarification]
    C -->|Unsupported| E[Unsupported Response]
    C -->|Valid| F[SQL Writer Agent]

    F --> G[SQL Validator Agent]

    G --> H{Validation Passed?}

    H -->|Yes| I[SQL Executor Agent]

    H -->|No| J{Correction Allowed?}

    J -->|Yes| K[SQL Correction Agent]
    K --> G

    J -->|No| L[Validation Failure]

    I --> M{Execution Successful?}

    M -->|Yes| N[Explainer Agent]
    M -->|No| O[Execution Failure]

    N --> P[END]
    D --> P
    E --> P
    L --> P
    O --> P
```

## 4. Request Lifecycle

1. User submits a natural language question.
2. Streamlit sends an HTTP POST request to FastAPI.
3. FastAPI validates the request using Pydantic.
4. Analytics Service invokes the LangGraph workflow.
5. Planner Agent identifies the analytical intent.
6. Context Builder retrieves relevant schema and metrics.
7. SQL Writer Agent generates a MySQL query.
8. SQL Validator Agent validates the generated SQL.
9. SQL Correction Agent handles eligible validation failures.
10. SQL Executor Agent executes the validated query.
11. Explainer Agent generates business insights.
12. FastAPI returns a structured analytics response.
13. Streamlit displays results, charts, SQL, and insights.
14. LangSmith records workflow traces.

## 5. Agent Responsibilities

| Agent | Input | Output |
|---|---|---|
| Planner | Natural language question | Structured query plan |
| SQL Writer | Query plan and schema context | Generated SQL |
| SQL Validator | Generated SQL | Validation result |
| SQL Correction | SQL and validation errors | Corrected SQL |
| SQL Executor | Validated SQL | Database results |
| Explainer | Query results and business context | Answer and insights |

## 6. Database Entity Relationships

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : receives
    PRODUCTS ||--o{ ORDER_ITEMS : included_in
    CATEGORIES ||--o{ PRODUCTS : classifies
    SELLERS ||--o{ PRODUCTS : sells
    ORDER_ITEMS ||--o{ RETURNS : returned
    PRODUCTS ||--o{ INVENTORY : stocked
    WAREHOUSES ||--o{ INVENTORY : stores
```

The database contains:

- 10 relational tables.
- 64 columns.
- 9 foreign key relationships.
- 100,000 synthetic orders.
- 20 predefined business metrics.

## 7. Schema-Aware Context Generation

Instead of sending the entire database schema for every
SQL generation request, the application builds relevant
schema context using the query plan.

The Schema Registry provides:

- Table discovery.
- Column discovery.
- Primary key metadata.
- Foreign key metadata.
- Relationship graph construction.
- Join path discovery.
- Related table expansion.

The Business Registry provides:

- Metric definitions.
- Calculation formulas.
- Required tables.
- Date filtering rules.
- Business constraints.

This approach reduces unnecessary context and helps
prevent invalid table and column references.

## 8. SQL Security Architecture

```mermaid
flowchart TD
    A[Generated SQL] --> B[SQL Security Validation]
    B --> C[Privacy Validation]
    C --> D[Schema Validation]
    D --> E[Join Validation]
    E --> F[Performance Validation]
    F --> G[Security Recheck]
    G --> H[MySQL EXPLAIN]
    H --> I[Executor Safety Checks]
    I --> J[Read-Only Database Account]
    J --> K[Query Execution]
```

Security controls include:

- SELECT-only analytical execution.
- Single-statement enforcement.
- Restricted SQL operation detection.
- Restricted column validation.
- Wildcard restrictions.
- Schema validation.
- Foreign key join validation.
- Query complexity limits.
- Maximum execution time of 10 seconds.
- Maximum result limit of 1,000 rows.
- Read-only database permissions.

Non-retryable security and privacy violations are not
eligible for automatic SQL correction.

## 9. LLM Integration

The application uses Google Gemini through LangChain.

Model:

gemini-3.5-flash-lite

LLM responsibilities:

- Natural language intent understanding.
- Structured query planning.
- SQL generation.
- SQL correction.
- Business result explanation when required.

Deterministic Python components handle SQL validation,
database execution, result comparison, and selected
simple explanations.

This hybrid approach reduces unnecessary LLM calls
and improves reliability.

## 10. Error Handling and Recovery

The application handles:

- Invalid user requests.
- Ambiguous questions.
- Unsupported analytical requests.
- SQL generation errors.
- SQL validation failures.
- Database connection failures.
- Query execution timeouts.
- LLM service errors.
- API rate limit errors.

Eligible SQL validation failures trigger a correction
workflow with a configurable retry limit.

The default maximum number of SQL correction attempts
is two.

## 11. Observability

LangSmith provides workflow tracing and monitoring.

Captured information includes:

- Agent execution traces.
- LLM inputs and outputs.
- Token consumption.
- Execution latency.
- Generated SQL.
- Validation results.
- Workflow status.
- Correction attempts.

FastAPI additionally provides request IDs, response
timing headers, and application request logging.

## 12. Evaluation Architecture

```mermaid
flowchart TD
    A[Golden Dataset] --> B[Evaluation Engine]

    B --> C[FastAPI Analytics Endpoint]
    B --> D[Trusted Reference SQL]

    C --> E[AI Generated Results]
    D --> F[Expected Database Results]

    E --> G[Result Comparison]
    F --> G

    G --> H[Accuracy Metrics]
    G --> I[Latency Metrics]
    G --> J[Token Usage Metrics]

    H --> K[CSV and JSON Reports]
    I --> K
    J --> K
```

### Measured Results

| Metric | Result |
|---|---:|
| Total Evaluation Questions | 20 |
| Passed Questions | 20 |
| Failed Questions | 0 |
| Analytical Execution Accuracy | 100% |
| Overall Benchmark Accuracy | 100% |
| Average Evaluation Latency | 3.936 seconds |
| Minimum Latency | 1.358 seconds |
| Maximum Latency | 8.727 seconds |
| Total LLM Calls | 40 |
| Total Tokens | 112,500 |

The evaluation compares generated query results against
reference SQL results using the same synthetic database.

## 13. Design Decisions

| Decision | Reason |
|---|---|
| Multi-agent architecture | Separation of responsibilities |
| LangGraph | Conditional routing and retry orchestration |
| MySQL | Relational data storage and local development |
| Gemini | Accessible LLM integration |
| FastAPI | Structured REST API services |
| Streamlit | Rapid interactive application development |
| SQLGlot | Deterministic SQL parsing and validation |
| Read-only database user | Prevent unauthorized data modification |
| Schema registry | Relevant database context generation |
| Business registry | Consistent analytical definitions |
| LangSmith | Workflow observability |
| Golden dataset | Reproducible accuracy measurement |

## 14. Deployment Architecture

Current implementation:

```mermaid
flowchart LR
    A[Local Browser] --> B[Streamlit Port 8501]
    B --> C[FastAPI Port 8000]
    C --> D[MySQL Port 3306]
    C --> E[Google Gemini API]
    C -.-> F[LangSmith Cloud]
```

The frontend, backend, and database run locally.

Gemini inference and LangSmith tracing use external
cloud services.

The application is not currently deployed on AWS.

## 15. Known Limitations

- Limited evaluation dataset.
- Synthetic data rather than production transactions.
- External LLM service dependency.
- No production authentication or authorization.
- No persistent conversational memory.
- No distributed execution infrastructure.
- Local process-based usage monitoring.
- Restricted column checks are not comprehensive
  data loss prevention.
- Trace redaction requires further implementation.
- LangSmith deprecated endpoint migration is pending.

## 16. Future Architecture Improvements

- Docker containerization.
- AWS deployment.
- Authentication and role-based authorization.
- Redis caching.
- Persistent usage monitoring.
- Distributed task execution.
- Advanced privacy and trace redaction.
- Larger independent evaluation datasets.
- CI/CD automation.

## 17. Conclusion

The E-commerce AI Analyst demonstrates a complete local
Natural Language-to-SQL application integrating multi-agent
orchestration, schema-aware query generation, deterministic
SQL validation, secure read-only execution, interactive
visualizations, and automated performance evaluation.