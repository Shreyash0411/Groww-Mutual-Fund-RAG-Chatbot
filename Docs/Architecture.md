# System Architecture: Mutual Fund FAQ Assistant

## 1. Overview
The Mutual Fund FAQ Assistant is a Retrieval-Augmented Generation (RAG) based system designed to answer factual queries about mutual funds using a strictly curated corpus. The architecture ensures that the assistant only generates responses from verified AMC, AMFI, and SEBI sources, effectively enforcing the "facts-only, no advice" policy.

## 2. High-Level Architecture
The system consists of four primary components:
1. **Data Ingestion Pipeline**: Extracts and processes information from official sources (URLs, PDFs).
2. **Knowledge Base (Vector Store)**: Stores document embeddings for semantic retrieval.
3. **Query Processing & Retrieval Engine**: Handles user input, classifies intent (factual vs. advisory), and retrieves relevant context.
4. **Generation Engine (LLM)**: Synthesizes retrieved data into concise, cited responses.

```mermaid
graph TD
    subgraph User Interface
        UI[Minimal Web Interface]
    end

    subgraph Application Backend
        API[FastAPI Backend]
        Guardrails[Intent & Guardrails Classifier]
    end

    subgraph RAG Core
        Retriever[Vector Database / Retriever]
        LLM[LLM Generator]
    end

    subgraph Data Ingestion
        Scheduler[GitHub Actions Cron Job]
        Scraper[Web/PDF Scraper]
        Chunker[Text Splitter & Embeddings]
    end

    UI -->|User Query| API
    API --> Guardrails
    Guardrails -->|Advisory / Invalid| Refusal[Refusal Handler]
    Guardrails -->|Factual Query| Retriever
    Retriever -->|Relevant Chunks| LLM
    LLM -->|3-Sentence Answer + Citation| API
    API --> UI

    Scheduler -->|Triggers at 10:30 AM IST| Scraper
    Scraper -->|Raw Text from AMC/AMFI/SEBI| Chunker
    Chunker -->|Vector Embeddings| Retriever
```

## 3. Component Details

### 3.1 Data Ingestion Pipeline
- **Sources**: 15–25 official URLs (Factsheets, KIM, SID, AMC FAQs, SEBI/AMFI guides).
- **Parsers**:
  - HTML parsers (e.g., BeautifulSoup/Playwright) for web pages.
  - PDF extractors (e.g., PyMuPDF) for scheme documents.
- **Chunking Strategy**: Recursive Character Text Splitting with metadata tracking (Source URL, Document Type, Extraction Date).
- **Embeddings**: BGE Embedding models (e.g., `BAAI/bge-small-en-v1.5` or `BAAI/bge-base-en-v1.5`) to convert chunks into dense vectors.
- **Automation (Scheduler)**: A GitHub Actions workflow configured with a cron expression (`0 5 * * *`) to automatically trigger the ingestion pipeline daily at 10:30 AM IST, ensuring the vector database stays up to date.

### 3.2 Knowledge Base (Vector Database)
- **Technology Choice**: Lightweight local vector store (e.g., ChromaDB, FAISS) or managed service (Pinecone, Qdrant).
- **Schema**:
  - `id`: Unique chunk ID
  - `vector`: Embedding representation
  - `metadata`: `{"source_url": "...", "date_fetched": "...", "scheme_name": "..."}`

### 3.3 Query Processing & Guardrails (The Triage Engine)
- **Input Validation**: Sanitizes user queries and strips personal identifiers (though the UI will explicitly advise against sharing PII).
- **Intent Classification / Guardrails**:
  - A lightweight LLM prompt or a dedicated classifier determines if a query is seeking advice/recommendations (e.g., *"Which fund should I buy?"*).
  - If classified as advice, the request is immediately routed to the **Refusal Handler** without querying the vector database.
  - The Refusal Handler returns a polite, pre-defined refusal template linking to SEBI/AMFI resources.

### 3.4 Retrieval & Generation Engine
- **Retrieval**: Performs a similarity search in the Vector Store using the user's embedded query to fetch the top-$K$ most relevant chunks.
- **Prompt Engineering**: The LLM is provided with a strict system prompt:
  - Context: The top-$K$ retrieved chunks.
  - Constraint 1: Answer using **only** the provided context. If the answer is not in the context, state "I do not have this information."
  - Constraint 2: Maximum 3 sentences.
  - Constraint 3: Do not offer opinions or calculations.
- **LLM Choice**: Google Gemini API (e.g., Gemini 1.5 Flash) suitable for strict instruction adherence and fast response times.

### 3.5 Application Backend & User Interface
- **Backend**: Python-based API (FastAPI) exposing endpoints for:
  - `/ask`: Receives queries and returns answers with citations.
- **Frontend**: A minimal HTML/JS, Streamlit, or Gradio UI featuring:
  - A persistent disclaimer: *"Facts-only. No investment advice."*
  - Example queries (e.g., *"What is the exit load for [Scheme]?"*).
  - Chat interface displaying the assistant's response alongside the mandatory footer: `“Last updated from sources: <date>”` and the citation hyperlink.

## 4. Security & Compliance
- **Zero Data Retention**: The system will not log or store user queries or conversation history in a persistent database to avoid accidental PII retention.
- **No Generative Hallucinations**: Strict temperature control (`temperature = 0.0`) and grounded prompt engineering ensure the model adheres entirely to the source context.
- **Source Transparency**: The extraction pipeline binds the original URL to every text chunk so the final output can deterministically cite the exact origin.

## 5. Deployment Strategy
- **Containerization**: Dockerize the FastAPI backend and UI.
- **Hosting**: Deployable on lightweight, free-tier or cost-effective platforms like Render, Railway, or Streamlit Community Cloud.
- **Vector Store**: For a small corpus (15–25 documents), the vector store can easily run in-memory or be saved to a local disk volume (e.g., ChromaDB's SQLite backend).
