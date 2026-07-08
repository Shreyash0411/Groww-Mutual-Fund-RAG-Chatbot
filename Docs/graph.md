# Mutual Fund RAG Assistant Architecture

This document illustrates the high-level architecture and data flow of the Mutual Fund RAG Assistant. 

The system is divided into two primary pipelines:
1. **Offline Data Ingestion Pipeline**: Responsible for gathering, processing, and storing mutual fund data.
2. **Online Query Pipeline**: Responsible for receiving user queries, filtering them through guardrails, and generating factual answers.

## Architecture Diagram

```mermaid
graph TD
    %% Define Styles
    classDef user fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:white;
    classDef offline fill:#10b981,stroke:#047857,stroke-width:2px,color:white;
    classDef online fill:#8b5cf6,stroke:#6d28d9,stroke-width:2px,color:white;
    classDef db fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:white;
    classDef llm fill:#ef4444,stroke:#b91c1c,stroke-width:2px,color:white;

    %% ---------------------------------------------
    %% OFFLINE DATA INGESTION PIPELINE (Green)
    %% ---------------------------------------------
    subgraph Offline [Offline Data Ingestion Pipeline]
        cron[GitHub Actions Cron Job\nRuns Daily]:::offline
        sources[Web Pages & PDFs\nHDFC Scheme URLs]:::offline
        scraper[Scraper / Extractor\nPyMuPDF / BeautifulSoup]:::offline
        chunker[Text Splitter\nRecursive Character]:::offline
        embed_model[Embedding Model\nBAAI/bge-small-en-v1.5]:::llm
        
        cron -->|Triggers| scraper
        sources -->|Read by| scraper
        scraper -->|Raw Text| chunker
        chunker -->|Text Chunks + Metadata| embed_model
    end

    %% Vector Database
    vdb[(ChromaDB Vector Store\nLocal Storage)]:::db
    embed_model -->|Store Embeddings| vdb

    %% ---------------------------------------------
    %% ONLINE QUERY PIPELINE (Purple)
    %% ---------------------------------------------
    subgraph Online [Online Query Pipeline / API]
        api[FastAPI Backend\n/ask Endpoint]:::online
        triage[Triage Engine / Intent Classifier\nGemini 1.5 Flash - Fast]:::llm
        refusal[Refusal Handler\nStandard Polite Reply]:::online
        retriever[Retriever Engine\nTop-K Similarity Search]:::online
        rag_prompt[Strict RAG Prompt\nSystem Instructions]:::online
        gen_llm[Generation LLM\nGemini 1.5 Flash - Strict]:::llm
        formatter[Response Formatter\nAttaches Citations]:::online
        
        api -->|Passes User Query| triage
        
        triage -->|If ADVISORY| refusal
        triage -->|If FACTUAL| retriever
        
        retriever -->|Queries| vdb
        vdb -->|Returns Top-3 Chunks| rag_prompt
        retriever -.->|Query + Context| rag_prompt
        
        rag_prompt --> gen_llm
        gen_llm --> formatter
        refusal --> formatter
    end

    %% Users
    user_ui([User Interface\nFrontend Widget]):::user
    user_ui -->|Sends Question| api
    formatter -->|Returns Final Answer| user_ui
```

## How It Works

### 1. Data Ingestion (The "Offline" Flow)
* **Trigger:** A GitHub Action runs daily.
* **Extraction:** Python scripts scrape the official HDFC mutual fund URLs to fetch the latest scheme details.
* **Chunking:** The large scraped text is divided into smaller, logical chunks.
* **Embedding & Storage:** An open-source model (`BGE-small`) converts these text chunks into numerical vectors (embeddings), which are then saved locally into our Vector Database (`ChromaDB`).

### 2. Query Processing (The "Online" Flow)
* **Input:** A user asks a question via the Frontend UI.
* **Triage (Guardrails):** A fast LLM determines if the question is "Factual" (e.g., *What is the exit load?*) or "Advisory" (e.g., *Should I invest?*).
  * If it's **Advisory**, it gets immediately stopped by the **Refusal Handler**, returning a polite disclaimer.
* **Retrieval:** If it's **Factual**, the system searches `ChromaDB` for the 3 most relevant data chunks related to the user's question.
* **Generation:** The exact text chunks and the user's question are sent to the main LLM (`Gemini`) along with strict instructions to *only* use the provided context and respond in 3 sentences max.
* **Output:** The final answer, paired with the source URL citation, is sent back to the user.
