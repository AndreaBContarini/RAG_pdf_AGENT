<div align="center">

<img src=".github/readme/banner.svg" alt="RAG PDF Agent banner: PDF pages become vector chunks, then an answer with sources" width="100%">

<br>

**Ask questions to your PDFs and get answers with the source chunks that backed them.**
**Supabase pgvector for retrieval, LangChain for the plumbing, and a small router that sends simple questions to Groq and the rest to OpenAI.**

<br>

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-pgvector-3FCF8E?logo=supabase&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4-412991?logo=openai&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-Llama%203%208B-F55036)
![PyPDF](https://img.shields.io/badge/PyPDF-PDF%20loader-red)

</div>

---

## Table of contents

- [See it in action](#see-it-in-action)
- [Features](#features)
- [Architecture](#architecture)
- [Ingestion](#ingestion)
- [Retrieval and answer flow](#retrieval-and-answer-flow)
- [Model routing](#model-routing)
- [Quickstart](#quickstart)
- [Configuration](#configuration)
- [Managing your PDFs](#managing-your-pdfs)
- [Project structure](#project-structure)
- [Tests](#tests)
- [Current state and limits](#current-state-and-limits)
- [Author](#author)

---

## See it in action

The repo ships with two sample PDFs in `data/`: the Monopoly rules (8 pages) and the Uno rules (4 pages).

```console
$ python populate_database.py
2 PDF validi trovati         # number of valid PDFs found in data/
...

$ python query_data.py "Come si gioca a Monopoly?"
⚡ Query semplice rilevata - utilizzo Groq per risparmiare costi
Risposta: content='...answer written by the model from the 5 retrieved chunks...' ...
Fonti: ['data/monopoly.pdf:0:0', 'data/monopoly.pdf:1:2', ...]
```

> [!NOTE]
> The output above is illustrative.
> The shape is exact: a line announcing the chosen provider, the model reply, and the list of chunk IDs in `<file>:<page>:<chunk index>` format.
> The reply text depends on the model and on what is in your database.

---

## Features

| Feature | What the code does |
| --- | --- |
| PDF ingestion | Reads every PDF in `data/` with `PyPDFDirectoryLoader` and checks the `%PDF` header first |
| Chunking | `RecursiveCharacterTextSplitter`, 800 characters per chunk, 80 characters of overlap |
| Stable chunk IDs | Each chunk gets an ID like `data/monopoly.pdf:3:1` (source, page, chunk index on that page) |
| Embeddings | `OpenAIEmbeddings` (LangChain), vectors stored as `VECTOR(1536)` |
| Vector store | Supabase Postgres with pgvector, through LangChain `SupabaseVectorStore`, cosine IVFFlat index |
| Retrieval | Top 5 chunks by similarity search |
| Grounded prompt | The model is told to answer only from the retrieved context |
| Cost-aware routing | Heuristic classifier: simple questions to Groq, complex ones to OpenAI |
| Manual override | `--force-openai` and `--force-groq` CLI flags |
| Provider fallback | If the OpenAI client cannot be built, the Groq client is used instead |
| Sources | Chunk IDs of the retrieved context are printed with every answer |

---

## Architecture

```mermaid
flowchart LR
    subgraph Offline["Ingestion (populate_database.py)"]
        A["PDFs in data/"] --> B["Load pages"]
        B --> C["Split into chunks"]
        C --> D["Embed"]
    end
    D --> V[("Supabase<br/>pgvector table 'documents'")]
    subgraph Online["Query (query_data.py)"]
        Q["Question"] --> E["Embed question"]
        E --> R["Top 5 similar chunks"]
        R --> P["Build prompt"]
        P --> M{"Router"}
        M -->|simple| G["Groq"]
        M -->|complex| O["OpenAI"]
        G --> X["Answer + sources"]
        O --> X
    end
    V --> R
```

Embeddings always come from OpenAI.
Only the answering model is routed.

---

## Ingestion

```mermaid
flowchart TD
    S["python populate_database.py"] --> V1["Validate PDFs in data/<br/>(header must be %PDF)"]
    V1 -->|none valid| STOP["Print message and exit"]
    V1 -->|some valid| RS{"--reset?"}
    RS -->|yes| CLR["Delete all rows from 'documents'"]
    RS -->|no| LD["Load pages"]
    CLR --> LD
    LD --> SP["Split: 800 chars, 80 overlap"]
    SP --> ID["Assign IDs: source:page:index"]
    ID --> EM["Embed with OpenAI"]
    EM --> UP["Insert into Supabase"]
```

<details>
<summary>Details worth knowing</summary>

- Invalid files are listed by name and skipped, valid ones are still indexed.
- The script prints how many documents are already in the table, then inserts every chunk it just produced.
  It does not compare against existing IDs, so running it twice without `--reset` stores the chunks twice.
- Chunk metadata carries the `id` used later as the "source" in answers.

</details>

---

## Retrieval and answer flow

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as query_data.py
    participant SB as Supabase pgvector
    participant OAI as OpenAI embeddings
    participant R as Router
    participant LLM as Groq or OpenAI

    U->>CLI: python query_data.py "question"
    CLI->>OAI: embed question
    OAI-->>CLI: query vector
    CLI->>SB: similarity_search(k=5)
    SB-->>CLI: 5 chunks with metadata
    CLI->>CLI: fill prompt with context + question
    CLI->>R: is_simple_query(question)?
    R-->>CLI: chosen provider
    CLI->>LLM: invoke(prompt)
    LLM-->>CLI: reply
    CLI-->>U: Risposta + Fonti (chunk IDs)
```

The prompt template (in Italian) asks the model to answer the question using only the provided context.

---

## Model routing

Routing lives in `query_data.py`.
The goal is to keep cheap questions off the expensive model.

```mermaid
flowchart TD
    Q["Question"] --> F{"Flag given?"}
    F -->|"--force-openai"| OA["OpenAI<br/>OPENAI_MODEL, default gpt-4"]
    F -->|"--force-groq"| GQ["Groq<br/>GROQ_MODEL, default llama3-8b-8192"]
    F -->|none| S{"is_simple_query?"}
    S -->|yes| K{"GROQ_API_KEY set?"}
    K -->|yes| GQ2["Groq llama3-8b-8192"]
    K -->|no| O35["OpenAI gpt-3.5-turbo"]
    S -->|no| C["OpenAI (default model)"]
    C -.->|"client build fails"| GQ3["Groq fallback"]
```

A question is "simple" when any of these is true:

1. It is shorter than 50 characters.
2. It contains one of the keywords (case-insensitive substring match): `cosa`, `chi`, `quando`, `dove`, `quanto`, `quanti`, `quale`, `come si chiama`, `quale è`, `definizione`, `significato`, `regola`, `regole`, `punto`, `punti`, `costo`, `prezzo`, `numero`, `quantità`, `tempo`, `durata`, `lunghezza`.
3. It starts with one of the matching question words (`quanti`, `quanto`, `quale`, `cosa`, `chi`, `dove`, `quando`, `come si chiama`, `definizione`, `significato`).
4. It has exactly one `?` and fewer than 10 words.

> [!TIP]
> The keywords are Italian and matched as substrings.
> For English questions, in practice the length rule and the single-question rule decide the route.
> Edit `is_simple_query` in `query_data.py` to tune it for your language.

### Cost notes (author's estimates)

[`COST_OPTIMIZATION.md`](COST_OPTIMIZATION.md) contains the author's own back-of-the-envelope numbers.
For example, for 100 queries per day split 70/30 between Groq and OpenAI, the author estimates 60 to 80 percent savings compared with OpenAI only.
These are estimates, not measurements: the code does not record cost or token usage.

The same file lists the Groq free-tier limits the author assumed for Llama 3 8B (30 requests per minute, 14,400 per day, 14,400 tokens per minute).
Check Groq's current limits before relying on them.

---

## Quickstart

**Prerequisites:** Python 3.9 or newer (the code uses `list[Document]` annotations), a Supabase project, an OpenAI API key, and optionally a Groq API key.

```bash
# 1. Clone and install
git clone https://github.com/AndreaBContarini/RAG_pdf_AGENT.git
cd RAG_pdf_AGENT
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure secrets (see the Configuration section)
cp env.example .env
#    then edit .env with your own values

# 3. Create the table in Supabase (after enabling the "vector" extension)
python setup_supabase.py

# 4. Index the PDFs in data/
python populate_database.py

# 5. Ask a question
python query_data.py "How do you play Monopoly?"
```

Step by step Supabase instructions are in [`SUPABASE_SETUP.md`](SUPABASE_SETUP.md).

> [!NOTE]
> `setup_supabase.py` creates the table through an `exec_sql` RPC function, which must already exist in your Supabase project.
> If it does not, run the two SQL statements contained in the script (a `documents` table with `id`, `content`, `metadata`, `embedding VECTOR(1536)`, plus the IVFFlat cosine index) in the Supabase SQL editor.
> LangChain's `SupabaseVectorStore` also queries through a similarity-search database function (by default named `match_documents`), which this repo does not create.

### CLI reference

```bash
python populate_database.py            # index PDFs from data/
python populate_database.py --reset    # wipe the table first, then index
python query_data.py "question"        # routed automatically
python query_data.py --force-openai "question"
python query_data.py --force-groq "question"
```

---

## Configuration

Copy `env.example` to `.env`.
`.env` is git-ignored.
Only variable names are listed here.

| Variable | Used for | Required |
| --- | --- | --- |
| `SUPABASE_URL` | Supabase project URL | Yes |
| `SUPABASE_KEY` | Supabase API key | Yes |
| `OPENAI_API_KEY` | Embeddings and OpenAI chat models | Yes |
| `OPENAI_MODEL` | OpenAI chat model, default `gpt-4` | No |
| `OPENAI_TEMPERATURE` | Default `0.1` | No |
| `GROQ_API_KEY` | Groq chat models | Optional, needed for Groq routing |
| `GROQ_MODEL` | Default `llama3-8b-8192` | No |
| `GROQ_TEMPERATURE` | Default `0.1` | No |

`env.example` also lists `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_REGION`, but no code in the repo reads them yet.

Tunable constants live at the top of the scripts: `CHUNK_SIZE`, `CHUNK_OVERLAP` and `DATA_PATH` in `populate_database.py`, `SIMILARITY_SEARCH_K` and `PROMPT_TEMPLATE` in `query_data.py`.

---

## Managing your PDFs

| Goal | What to do |
| --- | --- |
| Add a PDF | Copy it into `data/`, run `python populate_database.py` |
| Remove a PDF | Delete it from `data/`, run `python populate_database.py --reset` |
| Replace a PDF | Swap the file in `data/`, run `python populate_database.py --reset` |

`--reset` clears the whole table and rebuilds it from the files currently in `data/`.

---

## Project structure

```text
RAG_pdf_AGENT/
├── .github/readme/banner.svg    # README banner
├── data/                        # PDFs to index (Monopoly and Uno rules included)
│   ├── monopoly.pdf
│   └── Uno_Rules.pdf
├── get_embedding_function.py    # OpenAIEmbeddings factory
├── populate_database.py         # validate, load, chunk, ID, embed, insert
├── query_data.py                # retrieval, prompt, LLM routing, CLI
├── supabase_config.py           # Supabase client, vector store, clear and count helpers
├── setup_supabase.py            # table and index creation
├── requirements.txt             # dependencies (unpinned)
├── env.example                  # environment variable template
├── COST_OPTIMIZATION.md         # routing notes and the author's cost estimates
└── SUPABASE_SETUP.md            # Supabase walkthrough
```

---

## Tests

`pytest` is listed in `requirements.txt`, but the repository does not contain any test files yet.
Running `pytest` currently collects nothing.

---

## Current state and limits

> [!WARNING]
> At the time of writing, `query_data.py` on `main` does not parse.
> Inside `query_rag`, the `try` block mixes 4 and 8 space indentation, and `python -m py_compile query_data.py` fails with `SyntaxError: expected 'except' or 'finally' block`.
> The `except` branch also imports `handle_error` and `print_error_with_suggestions` from an `error_handler` module that is not in the repo.
> The ingestion side (`populate_database.py`, `supabase_config.py`, `setup_supabase.py`) compiles fine.
> Fixing the indentation and adding or removing the `error_handler` import is needed before the query commands above will run.

Other limits, all visible in the code:

- Re-running `populate_database.py` without `--reset` inserts duplicate chunks.
- Dependencies in `requirements.txt` are unpinned, and the code uses the older `langchain.schema` and `langchain.prompts` import paths, so a very recent LangChain may need those imports updated.
- Embeddings are OpenAI only.
  `boto3` is in `requirements.txt` and AWS variables are in `env.example`, but there is no Bedrock or Ollama code.
- No `LICENSE` file is present in the repository.
- `SUPABASE_SETUP.md` mentions a `test_rag.py` script, and `COST_OPTIMIZATION.md` mentions log files, neither of which exists in the repo.

---

## Author

<div align="center">

**Built by [Andrea Belli Contarini](https://github.com/AndreaBContarini), Co-founder & CTO @ [Martes AI](https://www.martes-ai.com)**

[GitHub](https://github.com/AndreaBContarini) · [Martes AI](https://www.martes-ai.com)

</div>
