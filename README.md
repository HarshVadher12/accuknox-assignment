# AccuKnox AI Security Engineer – Assignment Responses

## Overview

The three coding tasks have been completed in one Python repository, and I have tested them with 10 passing pytest tests. The written responses to the remaining questions are included below in the same order.

Candidate: Harsh Vadher, B.Tech CSE (Software Engineering), VIT Vellore · [github.com/HarshVadher12](https://github.com/HarshVadher12).

The code repository is available at [github.com/HarshVadher12/accuknox-assignment](https://github.com/HarshVadher12/accuknox-assignment). Setup and run instructions are in [How to run the code](#how-to-run-the-code) at the end of this page.

The following assumptions apply to all three tasks:

- The scripts use Python 3.10 or later. Matplotlib is the only additional runtime dependency, while HTTP requests are handled using Python's standard library.

- A mock REST API is included in src/mock_api.py to provide the sample data. This means that each task can run offline and can also be tested without depending on an external service. The sample files also contain a few deliberately invalid rows to demonstrate how the validation works.

- All SQL queries are parameterised to prevent input data from being used for SQL injection. Each script creates its database schema if it is not already present, and running a script more than once does not create duplicate records.

- The HTTP client only accepts http and https URLs. It retries timeouts, HTTP 429 responses and 5xx errors up to three times, using exponential backoff. Other 4xx errors are treated as failures and are not retried.

## Task 1: Books API to SQLite

The script src/books_to_sqlite.py retrieves book records from a REST API and stores them in a SQLite books table using an upsert operation. It then displays the records in a table arranged by publication year.

**Approach**

1. **Fetch:** By default, the script uses the public Open Library search API, which does not require an API key. It can also use any URL that returns a JSON list containing id, title, author and publication_year fields, including the bundled mock API.

2. **Normalise:** The two supported response formats are converted into a common Book record. If a record does not have a title, it is skipped. If the author is missing, it is set to Unknown, while a year that cannot be converted into a number is stored as NULL.

3. **Store:** The records are upserted within a single transaction. The stable ID provided by the API is used to identify each book, which prevents the same record from being inserted again when the data is refreshed.

4. **Display:** The script prints the stored books in a formatted table, arranged by publication year.

**Schema**

The script stores the data in a table named books and creates this table automatically if it does not already exist.

| Column           | Type    | Rules                               | Purpose                                                                                                   |
|------------------|---------|-------------------------------------|-----------------------------------------------------------------------------------------------------------|
| id               | Integer | Primary key, assigned automatically | Internal row number                                                                                       |
| external_id      | Text    | Required and must be unique         | The book's ID from the API. It is used to update an existing book rather than insert the same book again. |
| title            | Text    | Required                            | Title of the book                                                                                         |
| author           | Text    | Required; defaults to "Unknown"     | Author name, or multiple names separated by commas                                                        |
| publication_year | Integer | Optional; between 0 and 2100        | Year in which the book was first published                                                                |
| fetched_at       | Text    | Required                            | Date and time when the record was last retrieved                                                          |

There are also two indexes, one for author and another for publication_year. These help make searches and sorting based on these columns more efficient.

The following is a sample run using the mock API. It contains 10 records, including one record with an empty title:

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

The tests check both supported API response formats, confirm that records with invalid data are skipped, and verify that running the script twice does not create duplicate entries.

## Task 2: Student scores, average and bar chart

The script src/scores_chart.py retrieves student scores, checks each record for invalid data, calculates the class average (78.0 for the sample data) and saves the results as a PNG bar chart.

**Assumptions**

- There is no public API available for student scores, so the script uses the bundled mock endpoint at GET /scores. The API returns either a JSON list or an object containing a students list, with student_id, name and score fields. The --file option can also be used to read the same JSON format from a local file.

- Scores are expected to fall between 0 and 100. Records with non-numeric scores, scores outside this range or missing names are reported and excluded from the average, rather than being silently ignored.

- The average is calculated as the arithmetic mean of all valid scores. The median, minimum, maximum and standard deviation are also displayed to give a clearer view of the overall results.

**The sample run below contains 12 records, of which two are invalid:**

```
Valid records: 10  |  rejected: 2
  skipped -> record 10: missing or non-numeric score
  skipped -> record 11 (Priya): score 104.0 outside 0-100
Average score: 78.0  (median 79.5, min 55.0, max 97.0, std dev 12.53)
Chart saved to output/scores_chart.png
```

The chart arranges students according to their scores and displays each score directly on its bar. It also uses a dashed line to show the class average and highlights students whose scores are equal to or higher than that average, making the results easier to compare.

![Bar chart of student scores with the class average of 78.0 as a dashed line](output/scores_chart.png)

## Task 3: CSV user import into SQLite

The script src/csv_to_sqlite.py checks each row in a users CSV file and imports the valid records into a SQLite users table. The import is carried out in a single transaction, and any rows that are skipped are reported along with the reason.

**Assumptions**

- The CSV file must contain a header row with at least the name and email columns. Column names are treated as case-insensitive, any additional columns are ignored, and files containing an Excel BOM are also supported.

- Email addresses are trimmed and converted to lower case, while names are trimmed and any repeated spaces are reduced. Email validation uses a practical regular expression rather than attempting to implement the complete RFC 5322 standard.

- The email address is used as the unique key. By default, duplicate addresses found within the CSV file or already present in the database are skipped. If --upsert is used, the existing name is updated instead.

**Design choices**

| Concern         | How it is handled                                                                                                                  |
|-----------------|------------------------------------------------------------------------------------------------------------------------------------|
| Invalid data    | Each invalid row is checked and reported separately. If a required column is missing, the import stops before any data is written. |
| Duplicates      | Duplicates are checked in memory while reading the file, and the database also enforces uniqueness using UNIQUE COLLATE NOCASE.    |
| Partial failure | The complete import runs in one transaction. If an error occurs, the database is left unchanged.                                   |
| Large files     | Rows are read as a stream through csv.DictReader and inserted in batches of 500 using executemany.                                 |
| SQL injection   | All database queries use parameterised statements.                                                                                 |

The sample run below contains eight rows, including one invalid email address, one record with a missing name and one duplicate email address that differs only in letter case:

```
Rows read: 8 | inserted: 5 | updated: 0 | duplicates skipped: 1 | invalid: 2
  skipped -> line 5: invalid email 'isha.kapoor@example'
  skipped -> line 6: missing name
5 users now in output/users.db
```

## Most complex Python and database code

| Item                       | Link                                   | What it shows                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
|----------------------------|----------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Most complex Python code   | [esim-tool-manager](https://github.com/HarshVadher12/esim-tool-manager) | A command-line tool that installs, checks versions, updates and configures eSim's external tools, including Ngspice, KiCad and GHDL. It uses a JSON registry, which means new tools can be added without changing the code. It also detects the operating system and its package manager, runs commands through a safe subprocess wrapper and logs each action. The project contains 14 modules and around 970 lines of code, with 13 pytest tests using mocked subprocess calls. It was developed for the FOSSEE eSim internship screening task. |
| Most complex database code | [HackathonCoding – smart parking server](https://github.com/HarshVadher12/HackathonCoding/tree/main/Mathhackathon) | A Node.js and MongoDB (Mongoose) backend for a smart parking system. Each parking slot has a unique index and stores vehicle entry and exit records. The database is populated automatically on the first run, while REST endpoints manage bookings, exits and administrative actions. If MongoDB is unavailable, the server can fall back to in-memory storage.                                                                                                                                                                                  |

## Self-rating

I would rate my current ability as B (can code under supervision) across all four areas.

| Area          | Rating |
|---------------|--------|
| LLM           | B      |
| Deep Learning | B      |
| AI            | B      |
| ML            | B      |

## Architecture of an LLM chatbot

A production-ready LLM chatbot involves more than the language model itself. It needs an orchestrator around the model to secure incoming requests, retrieve relevant context, manage model and tool calls, validate the responses and record information for evaluation. The design below follows a retrieval-augmented generation (RAG) approach, which allows the chatbot to answer using the organisation's own documents instead of relying only on information learned during the model's training.

<img src="docs/chatbot_architecture.png" alt="LLM chatbot architecture diagram" width="320" />

Each user request passes through the orchestrator's steps in sequence. Document ingestion takes place separately, in an offline process, while each step is traced so that the system can be monitored and evaluated.

**Key components**

1. **Channel and API gateway:** Users can access the chatbot through web, Slack or API clients. These requests pass through a gateway that manages authentication (SSO/OAuth), rate limits for individual users and request-size limits.

2. **Orchestrator:** This is the main control loop that manages each user request. It calls the guardrails, retriever, prompt builder, model and tools in the required order, while also handling retries, timeouts and streaming. Frameworks such as LangChain and LlamaIndex can help with this process, although a smaller hand-written loop may be easier to review and audit.

3. **Input guardrails:** These checks identify prompt-injection and jailbreak attempts, remove personal information (PII) and secrets before they reach the model, and make sure that requests follow the defined topic policy.

4. **Memory:** Short-term memory contains the recent conversation and is shortened or summarised when needed to fit within the model's context window. Long-term memory can store details such as user preferences or previous support tickets, and this information is retrieved in a similar way to documents.

5. **Knowledge pipeline (offline):** Document loaders collect the required files, which are then cleaned and divided into smaller chunks of a few hundred tokens, with some overlap between them. These chunks are converted into embeddings and stored in a vector database along with metadata such as the source, date and access-control tags.

6. **Retriever and reranker (online):** Hybrid search combines vector search with keyword or BM25 search to retrieve relevant results. The results are filtered according to the user's permissions, and a cross-encoder reranker is then used to keep the most relevant candidates.

7. **Prompt builder:** This component combines the system prompt, retrieved text chunks, memory and the user's question while staying within the token limit. Retrieved content is clearly marked as untrusted data so that it is not treated as an instruction.

8. **LLM layer:** The model can be accessed through a hosted API or run using a self-hosted open model. A model router can select a less expensive model for simpler requests and switch to another provider if the first one becomes unavailable.

9. **Tools (function calling):** Functions such as ticket creation, search and database lookups are made available to the model through clearly defined interfaces and credentials with limited permissions. Any tool that can make changes or trigger an action should require user confirmation.

10. **Output guardrails:** Before a response is shown, the system checks whether it is supported by the retrieved sources and adds citations where required. It also scans for leaked personal information or system-prompt content, and encodes the output before displaying it as HTML or sending it to another system.

11. **Observability and evaluation:** Each request is traced, including the prompt, retrieved chunks, token usage, latency and cost. User feedback is collected, and an offline test set is run whenever the prompt or model is changed so that any drop in performance can be identified.

**How to build it, at a high level**

1.  Define the scope first by identifying who will use the chatbot, which questions it should and should not answer, and the expected latency and cost for each response.

2.  Build the knowledge pipeline and evaluate the quality of retrieval using a labelled set of questions and a metric such as recall@k. This should be done before adding the LLM, so that retrieval quality can be assessed separately.

3.  Once retrieval is working reliably, integrate the LLM with a strict system prompt and source citations, and then add the required guardrails.

4.  Prepare an evaluation set of around 100 real questions, along with their expected answers and sources. Use it to measure whether responses are grounded in the available information, relevant to the question and correct when refusing a request.

5.  Add tools and memory only after the answers are reliable. The system can then be introduced to a small group of users while tracing and monitoring are enabled.

**Security controls, mapped to the OWASP Top 10 for LLM Applications (2025)**

| Risk                                                          | Control in this design                                                                                                                  |
|---------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| Prompt injection, both direct and through retrieved documents | An input classifier checks requests, retrieved text is treated as data rather than instructions, and tool actions require confirmation. |
| Disclosure of sensitive information                           | Personal information is redacted from both input and output, and access-control filters are applied during retrieval.                   |
| System prompt leakage                                         | Secrets are not stored in prompts, and the output is scanned for any system-prompt content.                                             |
| Weaknesses in vectors and embeddings                          | The vector database applies filters based on tenant or user role, and ingestion sources are signed and reviewed.                        |
| Excessive agency                                              | Tools use credentials with limited permissions, only approved functions are available, and actions require human approval.              |
| Improper output handling                                      | Output is encoded and checked against the required schema before it is rendered or executed.                                            |
| Unbounded consumption                                         | Rate limits, token limits for each request and user, and cost alerts are used to control usage.                                         |

The retrieval service applies permission and tenant filters using the identity of the authenticated user. These checks should not be left to the model, as a manipulated prompt must not be able to expand the information that can be retrieved.

## Vector databases

A vector database stores embeddings, which are lists of numbers representing the meaning of text, images or code. It uses these embeddings to find stored items that are closest in meaning to a given query. For the multi-tenant security knowledge assistant described below, I would choose Qdrant.

**How it works**

1. **Embed:** An embedding model converts each data chunk into a vector, which may contain 384 or 1,024 numbers, for example. Content with a similar meaning is placed close together in the vector space. This means that a phrase such as 'pod escaped its container' can be matched with 'container breakout', even when the two phrases do not share the same keywords.

2. **Index:** Comparing a query with every stored vector gives an exact result, but this becomes slow when there are millions of records. To make searches faster, vector databases use approximate nearest neighbour (ANN) indexes. These include HNSW, which uses a layered graph to move towards the closest results; IVF, which groups vectors into clusters and searches the nearest clusters; and quantisation, which compresses vectors to reduce memory usage.

3. **Query:** The query is converted into an embedding using the same model, after which the index returns the top-k closest vectors. Similarity can be measured using cosine similarity, dot product or Euclidean distance. Results are generally returned within milliseconds, although approximate search can sometimes reduce recall slightly.

A vector database offers more than a standard ANN library such as FAISS. Along with the index, it can store metadata for each vector, apply filters during searches, support inserts and deletes without rebuilding the entire index, and provide persistence, replication, access control and hybrid search that combines vector similarity with keyword matching.

**Options compared**

| Option   | Type                                                       | Best fit                                                                                                                                  | What to consider                                                                                                                                     |
|----------|------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| pgvector | PostgreSQL extension                                       | Suitable for teams already using PostgreSQL, particularly with up to a few million vectors that need to be combined with relational data. | Filtered ANN searches need tuning, including iterative scans introduced in version 0.8.0. Scaling also depends on PostgreSQL's own scaling approach. |
| Qdrant   | Open-source Rust engine, available as self-hosted or cloud | Useful when the workload involves extensive metadata filtering, multiple tenants, and hybrid dense and sparse search.                     | It adds another service that needs to be operated and monitored.                                                                                     |
| Milvus   | Open-source distributed engine                             | Designed for very large datasets, from hundreds of millions to billions of vectors, and supports GPU indexes.                             | It has several components to manage, including coordinators, object storage and a message queue.                                                     |
| Weaviate | Open-source engine with built-in modules                   | Offers built-in vectorisation and hybrid search with less additional integration work.                                                    | Its module ecosystem can create tighter dependencies.                                                                                                |
| Pinecone | Fully managed SaaS                                         | A quick way to get started without managing the underlying infrastructure.                                                                | Data is stored outside your own infrastructure, and costs depend on usage.                                                                           |
| Chroma   | Lightweight, embedded database                             | Useful for prototypes, notebooks and local applications.                                                                                  | It is not designed for large-scale, multi-tenant production workloads.                                                                               |

**The problem: a security knowledge assistant for a cloud-security platform**

A cloud-security vendor wants to provide an assistant that helps each customer's security team investigate runtime alerts. For example, a user might ask, 'Have we seen this process-execution pattern before, and what policy blocks it?' To answer this, the assistant needs to retrieve information from three sources:

- Each customer's own alert history and incident notes, which must remain private and must not be accessible to other customers.

- Shared information, including CVE advisories, the vendor's runbooks and policy templates.

- Security policies that are specific to each customer.

The system is expected to handle around 20 million chunks across 500 tenants, with the data growing daily. Each query must be filtered by tenant and may also need filters for severity, time range or workload. Exact identifiers such as CVE-2024-3094 must be matched reliably. The database must also support self-hosting for customers with on-premises or data-residency requirements, while keeping p95 retrieval latency below 100 ms.

**Choice: Qdrant**

| Requirement                                  | Why Qdrant fits                                                                                                                                                                       |
|----------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Strict filters on every query                | It can build additional HNSW connections for indexed payload fields. This helps filtered searches retain recall instead of returning too few results.                                 |
| Tenant isolation                             | Payload-based multitenancy and a tenant index keep each tenant's points organised. Tiered multitenancy, introduced in v1.16, also allows a large tenant to be moved to its own shard. |
| Exact identifiers as well as semantic search | Dense and sparse (BM25-style) vectors can be stored in the same collection. This supports hybrid search, allowing identifiers such as CVE IDs and hostnames to be matched reliably.   |
| Self-hosting and data residency              | Qdrant is open source under Apache 2.0 and can run as a single binary or in a Kubernetes deployment. The same API is also available through Qdrant Cloud.                             |
| Access control                               | It supports API keys and role-based access control. Filters are also applied at query time using the verified identity of the caller.                                                 |
| Memory requirements for 20M+ vectors         | Scalar or binary quantisation and on-disk storage help reduce RAM usage, while sharding and replication support scaling.                                                              |

For this use case, pgvector would be a suitable choice if the system had fewer than around 1–2 million vectors and was already using PostgreSQL. However, the requirement here involves more than 20 million vectors and frequent filtering across multiple tenants, which is an area where Qdrant is particularly suited. Pinecone does not meet the self-hosting requirement, while Milvus can handle this scale but introduces more operational components than this workload requires.

Tenant isolation should never depend on the LLM or on instructions written in the prompt. Instead, the retrieval service adds the tenant filter using the authenticated user's token. This ensures that even if a request contains a prompt-injection attempt, it cannot expand the search to include another customer's data.

## Project I am proud of: AirPollution Neutralizer

**Live demo:** <https://air-pollution-neutralizer.vercel.app/> · **Code:** <https://github.com/HarshVadher12/AirPollutionNeutralizer>

AirWatch Pro is a browser-based application that monitors air quality and simulates pollution neutralisation. It was developed as a three-person team project for a Software Engineering course at VIT.

**Why it is hard**

1.  The project uses live weather and pollution API data, which can be noisy, to produce physical predictions. This involves a Gaussian dispersion model and multi-model regression across six pollutants (PM2.5, PM10, NO₂, SO₂, CO and O₃), with a separate reagent-based neutralisation curve for each pollutant.

2.  The AI advice feature makes model calls in parallel for each simulation step using Promise.all. This helps identify which pollutant is dominant at each stage, but it also means that slow responses, partial failures and inconsistent outputs need to be handled carefully so that the dashboard remains responsive.

3.  Since the numerical results cannot be verified just by looking at them, I created a test suite containing 109 tests. It identified two actual bugs in the regression function, after which I also ported the core algorithms to C++17.

## Sources
- [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/)
- [Qdrant: filtering in vector search](https://qdrant.tech/articles/vector-search-filtering/)
- [Qdrant 1.16 release notes (tiered multitenancy)](https://qdrant.tech/blog/qdrant-1.16.x/)
- [Qdrant multitenancy example](https://qdrant.tech/documentation/examples/multitenancy/)
- [pgvector 0.8.0 release (iterative index scans)](https://www.postgresql.org/about/news/pgvector-080-released-2952/)
- [Open Library search API](https://openlibrary.org/dev/docs/api/search)

## How to run the code

```bash
pip install -r requirements.txt

python src/mock_api.py              # terminal 1: local mock API on http://127.0.0.1:8000

python src/books_to_sqlite.py --url http://127.0.0.1:8000/books   # Task 1 (mock API)
python src/books_to_sqlite.py                                      # Task 1 (live Open Library API)
python src/scores_chart.py --url http://127.0.0.1:8000/scores     # Task 2
python src/csv_to_sqlite.py data/users.csv                         # Task 3 (add --upsert to update names)

python -m pytest -q                 # 10 tests; they start their own mock API
```

On Windows PowerShell, run the mock API in a second terminal, or start it in the background with
`$api = Start-Process python -ArgumentList "src/mock_api.py" -PassThru -NoNewWindow` and stop it with `Stop-Process -Id $api.Id`.

Outputs are written to `output/` (`books.db`, `users.db`, `scores_chart.png`).

**Project layout**

```
src/        books_to_sqlite.py, scores_chart.py, csv_to_sqlite.py, http_client.py, mock_api.py
data/       sample books.json, scores.json, users.csv (each includes deliberately invalid rows)
tests/      pytest suite: unit tests and end-to-end runs against the mock API
docs/       architecture diagram and the Word version of these responses
output/     generated databases and chart
```
