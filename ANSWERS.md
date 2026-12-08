# AccuKnox AI Security Engineer – Assignment Responses

**Candidate:** Harsh Vadher, B.Tech CSE (Software Engineering), VIT Vellore · [github.com/HarshVadher12](https://github.com/HarshVadher12)

## Contents

- [Problem Statement 1](#problem-statement-1)
  - [Task 1: Books API to SQLite](#task-1-books-api-to-sqlite)
  - [Task 2: Student scores, average and bar chart](#task-2-student-scores-average-and-bar-chart)
  - [Task 3: CSV user import into SQLite](#task-3-csv-user-import-into-sqlite)
  - [Q4–Q5: Most complex Python and database code](#q4q5-most-complex-python-and-database-code)
- [Assignment 2](#assignment-2)
  - [Q1: Self-rating](#q1-self-rating)
  - [Q2: Architecture of an LLM chatbot](#q2-architecture-of-an-llm-chatbot)
  - [Q3: Vector databases](#q3-vector-databases)
- [Assignment 3: Project I am proud of](#assignment-3-project-i-am-proud-of)
- [Sources](#sources)

---

# Problem Statement 1

The three coding tasks are in this repository, under `src/`, with 10 passing pytest tests. The [README](README.md) has setup steps and sample output.

Assumptions that apply to every task:

- Python 3.10+. The only runtime dependency is matplotlib; HTTP calls use the standard library.
- A bundled mock REST API (`src/mock_api.py`) serves the sample data, so every task runs offline and in tests. Each sample file includes some deliberately bad rows to show the validation.
- All SQL is parameterised, so input data cannot inject SQL. Each script creates its own schema if it is missing, and re-running a script never creates duplicate rows.
- The HTTP client accepts only http(s) URLs. It retries timeouts, HTTP 429 and 5xx errors three times with exponential backoff, and fails fast on other 4xx errors.

## Task 1: Books API to SQLite

`src/books_to_sqlite.py` fetches books from a REST API, upserts them into a SQLite `books` table and prints them as a table sorted by publication year.

**Approach**

1. **Fetch.** By default it calls the public Open Library search API (no key needed). It can also be pointed at any URL that returns a JSON list of `{id, title, author, publication_year}`, such as the bundled mock.
2. **Normalise.** Both response shapes map to one `Book` record. Records with no title are skipped, a missing author becomes `Unknown`, and a non-numeric year becomes `NULL`.
3. **Store.** Rows are upserted in one transaction, keyed on the API's stable id, so re-running the script refreshes rows instead of duplicating them.
4. **Display.** A formatted console table, ordered by publication year.

**Schema**

The data is stored in one table called `books`, which the script creates automatically if it does not exist yet.

| Column | Type | Rules | Purpose |
| --- | --- | --- | --- |
| id | Integer | Primary key, assigned automatically | Internal row number |
| external_id | Text | Required, must be unique | The book's ID from the API, used to update a book instead of inserting it twice |
| title | Text | Required | Book title |
| author | Text | Required, defaults to "Unknown" | Author name, or several names separated by commas |
| publication_year | Integer | Optional, between 0 and 2100 | Year the book was first published |
| fetched_at | Text | Required | Date and time the record was last fetched |

Two indexes, one on `author` and one on `publication_year`, speed up searching and sorting by those columns.

**Sample run** against the mock API (10 records, one with an empty title):

```
Fetched 9 books, upserted 9; 9 books now in output/books.db

Title                                       | Author                       | Year
--------------------------------------------+------------------------------+-----
The Pragmatic Programmer                    | Andrew Hunt, David Thomas    | 1999
Security Engineering                        | Ross Anderson                | 2001
Clean Code                                  | Robert C. Martin             | 2008
Fluent Python                               | Luciano Ramalho              | 2015
...
SQLite Pocket Guide                         | Unknown                      | -
```

Tests cover both response shapes, skipping bad records, and running the script twice without creating duplicates.

## Task 2: Student scores, average and bar chart

`src/scores_chart.py` fetches scores, rejects invalid records, computes the class average (78.0 on the sample data) and saves a bar chart as a PNG.

**Assumptions**

- No public student-scores API exists, so the source is the bundled mock at `GET /scores`. The contract is a JSON list (or `{"students": [...]}`) of `{student_id, name, score}`; `--file` reads the same JSON from disk.
- Scores are on a 0–100 scale. Non-numeric or out-of-range scores, and records with no name, are reported and left out of the average rather than silently dropped.
- The average is the arithmetic mean of valid scores. The median, min, max and standard deviation are printed alongside it.

**Sample run** (12 records, two of them invalid):

```
Valid records: 10  |  rejected: 2
  skipped -> record 10: missing or non-numeric score
  skipped -> record 11 (Priya): score 104.0 outside 0-100
Average score: 78.0  (median 79.5, min 55.0, max 97.0, std dev 12.53)
Chart saved to output/scores_chart.png
```

The chart sorts students by score, prints each value on its bar, draws the class average as a dashed line and highlights students at or above it, so the result is visible at a glance:

![Bar chart of ten students' test scores sorted high to low, with the class average of 78.0 as a dashed line](output/scores_chart.png)

## Task 3: CSV user import into SQLite

`src/csv_to_sqlite.py` validates each row of a users CSV and imports the valid ones into a SQLite `users` table in a single transaction, reporting every skipped row and the reason.

**Assumptions**

- The CSV has a header row with at least `name` and `email` (case-insensitive). Extra columns are ignored, and an Excel BOM is handled.
- Emails are trimmed and lower-cased; names are trimmed with repeated spaces collapsed. Email format is checked with a practical regex, not the full RFC 5322 grammar.
- Email is the unique key. Duplicates within the file or already in the database are skipped by default; `--upsert` updates the name instead.

**Design choices**

| Concern | How it is handled |
| --- | --- |
| Bad data | Row-level validation with a report per skipped row; a missing required column stops the import before anything is written |
| Duplicates | Checked in memory within the file, and enforced in the database by `UNIQUE COLLATE NOCASE` |
| Partial failure | The whole file runs in one transaction, so an error leaves the database unchanged |
| Large files | Rows stream through `csv.DictReader` and are inserted in batches of 500 with `executemany` |
| SQL injection | Parameterised queries only |

**Sample run** (8 rows: one invalid email, one missing name, one duplicate differing only by case):

```
Rows read: 8 | inserted: 5 | updated: 0 | duplicates skipped: 1 | invalid: 2
  skipped -> line 5: invalid email 'isha.kapoor@example'
  skipped -> line 6: missing name
5 users now in output/users.db
```

## Q4–Q5: Most complex Python and database code

| Item | Link | What it shows |
| --- | --- | --- |
| Most complex Python code | [esim-tool-manager](https://github.com/HarshVadher12/esim-tool-manager) | A CLI that installs, version-checks, updates and configures eSim's external tools (Ngspice, KiCad, GHDL), driven by a JSON registry so new tools need no code changes. Detects the OS and its package manager, runs commands through a safe subprocess wrapper, logs every action, and has 13 pytest tests with mocked subprocess calls (14 modules, about 970 lines). Built for the FOSSEE eSim internship screening task. |
| Most complex database code | [HackathonCoding – smart parking server](https://github.com/HarshVadher12/HackathonCoding/tree/main/Mathhackathon) | A Node.js and MongoDB (Mongoose) backend for a smart parking system. Parking slots have a unique index and embedded vehicle entry/exit records; the database seeds itself on first run; REST endpoints handle booking, exit and admin actions; and the server falls back to in-memory storage if MongoDB is unreachable. |

---

# Assignment 2

## Q1: Self-rating

I rate myself B (can code under supervision) in all four areas.

| Area | Rating |
| --- | --- |
| LLM | B |
| Deep Learning | B |
| AI | B |
| ML | B |

## Q2: Architecture of an LLM chatbot

A production LLM chatbot is mostly not the model. It is an orchestrator wrapped around the model: it secures the input, retrieves the right context, calls the model and tools, checks the output, and records everything for evaluation. The design below uses retrieval-augmented generation (RAG), so answers come from the organisation's own documents rather than only from the model's training data.

![LLM chatbot architecture](docs/chatbot_architecture.png)

Each user turn passes through the orchestrator's five steps in order. Ingestion runs offline, and every step is traced for observability and evaluation.

**Key components**

1. **Channel and API gateway.** Web, Slack or API clients connect through a gateway that handles authentication (SSO/OAuth), per-user rate limits and request size limits.
2. **Orchestrator.** The control loop that runs each turn: it calls the guardrails, retriever, prompt builder, model and tools in order, and handles retries, timeouts and streaming. Frameworks such as LangChain or LlamaIndex help, but a small hand-written loop is easier to audit.
3. **Input guardrails.** Detect prompt-injection and jailbreak attempts, redact PII and secrets before they reach the model, and enforce topic policy.
4. **Memory.** Short-term memory is the recent conversation, trimmed or summarised to fit the context window. Long-term memory holds user preferences or past tickets and is itself retrieved like documents.
5. **Knowledge pipeline (offline).** Loaders pull documents, which are cleaned, split into chunks of a few hundred tokens with overlap, embedded, and stored in a vector database with metadata such as source, date and access-control tags.
6. **Retriever and reranker (online).** Hybrid search (vector plus keyword/BM25) fetches candidates, filtered by the user's permissions; a cross-encoder reranker keeps the best few.
7. **Prompt builder.** Combines the system prompt, retrieved chunks (clearly marked as untrusted data), memory and the user's question, within a token budget.
8. **LLM layer.** A hosted API or a self-hosted open model, behind a router that can pick a cheaper model for simple turns and fall back if a provider fails.
9. **Tools (function calling).** Ticketing, search or database lookups exposed as typed functions with least-privilege credentials; anything with side effects needs user confirmation.
10. **Output guardrails.** Check that the answer is grounded in the retrieved sources, add citations, scan for leaked PII or system prompt text, and encode output before rendering it as HTML or passing it to another system.
11. **Observability and evaluation.** Trace every turn (prompt, retrieved chunks, tokens, latency, cost), collect user feedback, and run an offline test set on every prompt or model change to catch regressions.

**How to build it, at a high level**

1. Define scope: who the users are, which questions are in and out of scope, and the latency and cost budget per answer.
2. Build the knowledge pipeline and measure retrieval quality (recall@k on a labelled question set) before involving the LLM at all.
3. Add the LLM with a strict system prompt and citations, then the guardrails.
4. Build an evaluation set (around 100 real questions with expected answers and sources) and track groundedness, answer relevance and refusal correctness.
5. Add tools and memory only once answers are reliable, then roll out to a small group with tracing on.

**Security controls, mapped to the OWASP Top 10 for LLM Applications (2025)**

| Risk | Control in this design |
| --- | --- |
| Prompt injection, direct and indirect via retrieved documents | Input classifier; retrieved text wrapped as data, never instructions; tools need confirmation |
| Sensitive information disclosure | PII redaction on input and output; access-control filters at retrieval time |
| System prompt leakage | No secrets in prompts; output scan for system prompt text |
| Vector and embedding weaknesses | Per-tenant or per-role filters in the vector DB; signed, reviewed ingestion sources |
| Excessive agency | Least-privilege tool credentials; allow-listed functions; human approval for actions |
| Improper output handling | Output encoding and schema validation before rendering or execution |
| Unbounded consumption | Rate limits, token caps per request and per user, cost alerts |

Permission and tenant filters are applied by the retrieval service from the authenticated user's identity, never by the model, so a manipulated prompt cannot widen what is retrieved.

## Q3: Vector databases

A vector database stores embeddings (lists of numbers that capture the meaning of text, images or code) and finds the stored items closest to a query embedding. For the problem defined below, a multi-tenant security knowledge assistant, I would choose Qdrant.

**How it works**

1. **Embed.** An embedding model turns each chunk of data into a vector, for example 384 or 1,024 numbers. Items with similar meaning land close together, so "pod escaped its container" sits near "container breakout" even though they share no keywords.
2. **Index.** Comparing a query against every stored vector is exact but slow at millions of items. Vector databases build approximate nearest neighbour (ANN) indexes instead: HNSW (a layered graph walked greedily towards the query), IVF (vectors grouped into clusters, only the nearest clusters searched) and quantisation (vectors compressed to cut memory several times over).
3. **Query.** The query is embedded with the same model, and the index returns the top-k nearest vectors by cosine similarity, dot product or Euclidean distance, typically in milliseconds, at the cost of slightly imperfect recall.

What separates a vector database from a plain ANN library such as FAISS is everything around the index: metadata stored with each vector, filtering on that metadata during search, inserts and deletes without full rebuilds, persistence, replication, access control and hybrid search that combines vectors with keyword matching.

**Options compared**

| Option | Type | Best fit | Watch out for |
| --- | --- | --- | --- |
| pgvector | PostgreSQL extension | Teams already on Postgres; up to a few million vectors; vectors joined with relational data | Filtered ANN needs tuning (iterative scans since 0.8.0); scaling out is Postgres's scaling story |
| Qdrant | Open-source engine (Rust), self-hosted or cloud | Heavy metadata filtering, multi-tenancy, hybrid dense and sparse search | One more service to run and monitor |
| Milvus | Open-source distributed engine | Hundreds of millions to billions of vectors; GPU indexes | Several moving parts (coordinators, object storage, message queue) to operate |
| Weaviate | Open-source engine with built-in modules | Built-in vectorisation and hybrid search with little glue code | Module ecosystem adds coupling |
| Pinecone | Fully managed SaaS | No operations at all; quick start | Data leaves your infrastructure; usage-based cost |
| Chroma | Lightweight, embedded | Prototypes, notebooks, local apps | Not aimed at large multi-tenant production |

**The problem: a security knowledge assistant for a cloud-security platform**

A cloud-security vendor wants an assistant that helps each customer's security team investigate runtime alerts. It answers questions such as "Have we seen this process-execution pattern before, and what policy blocks it?" by retrieving from three sources:

- Each customer's own alert history and incident notes, which must never be visible to another customer.
- Shared knowledge: CVE advisories, the vendor's runbooks and policy templates.
- Per-customer security policies.

Requirements: about 20 million chunks across 500 tenants, growing daily; every query filtered by tenant plus severity, time range or workload; exact identifiers such as `CVE-2024-3094` must match reliably; the system must be self-hostable for customers with on-premises or data-residency needs; p95 retrieval latency under 100 ms.

**Choice: Qdrant**

| Requirement | Why Qdrant fits |
| --- | --- |
| Strict filters on every query | Builds extra HNSW edges for indexed payload fields, so filtered searches keep their recall instead of returning too few results |
| Tenant isolation | Payload-based multitenancy with a tenant index keeps each tenant's points together; tiered multitenancy (v1.16) lets a large tenant move to its own shard |
| Exact IDs alongside meaning | Dense and sparse (BM25-style) vectors in the same collection give hybrid search, so CVE IDs and hostnames match exactly |
| Self-hosting and data residency | Open source (Apache 2.0), a single binary or a Kubernetes deployment; the same API on Qdrant Cloud |
| Access control | API keys and role-based access control, plus filters applied at query time from the caller's verified identity |
| 20M+ vectors in memory budget | Scalar or binary quantisation and on-disk storage cut RAM, with sharding and replication for scale-out |

**Why not the others for this problem:** pgvector would be my pick below about 1 to 2 million vectors on an existing Postgres, but this workload's filter-heavy multi-tenant search at 20M+ vectors is Qdrant's core strength. Pinecone fails the self-hosting requirement. Milvus handles the scale but brings more operational overhead than 20 million vectors justify.

**Security note:** tenant isolation must never depend on the LLM or the prompt. The tenant filter is added by the retrieval service from the authenticated user's token, so a prompt-injected request cannot widen the search to another customer's data.

---

# Assignment 3: Project I am proud of

## AirPollution Neutralizer

**Live demo:** [air-pollution-neutralizer.vercel.app](https://air-pollution-neutralizer.vercel.app/) · **Code:** [github.com/HarshVadher12/AirPollutionNeutralizer](https://github.com/HarshVadher12/AirPollutionNeutralizer)

AirPollution Neutralizer (AirWatch Pro) is a browser-based air-quality monitor and pollution-neutralisation simulator, built as a three-person team project for a Software Engineering course at VIT.

**Why it is hard**

1. It turns live, noisy weather and pollution API data into physical predictions: a Gaussian dispersion model plus multi-model regression across six pollutants (PM2.5, PM10, NO₂, SO₂, CO, O₃), each with its own reagent-based neutralisation curve.
2. AI advice runs as parallel per-step model calls (`Promise.all`) to detect which pollutant dominates at each step, so slow responses, partial failures and inconsistent outputs have to be handled without freezing the dashboard.
3. The numerical results cannot be checked by eye, so I wrote a 109-test suite that caught two real bugs in the regression function, then ported the core algorithms to C++17.

---

## Sources

- [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/)
- [Qdrant: filtering in vector search](https://qdrant.tech/articles/vector-search-filtering/)
- [Qdrant 1.16 release notes (tiered multitenancy)](https://qdrant.tech/blog/qdrant-1.16.x/)
- [Qdrant multitenancy example](https://qdrant.tech/documentation/examples/multitenancy/)
- [pgvector 0.8.0 release (iterative index scans)](https://www.postgresql.org/about/news/pgvector-080-released-2952/)
- [Open Library search API](https://openlibrary.org/dev/docs/api/search)
