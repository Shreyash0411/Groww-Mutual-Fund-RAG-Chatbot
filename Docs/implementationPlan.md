# Implementation Plan: Mutual Fund FAQ Assistant

* [ ]

## Phase 1: Project Initialization & Environment Setup

**Goal**: Set up the foundational structure and development environment.

- [ ] **Step 1.1**: Initialize the project repository (Git) and create the standard directory structure (e.g., `src/`, `data/`, `docs/`, `notebooks/`).
- [ ] **Step 1.2**: Set up a virtual environment (e.g., `venv` or `conda`) and create a `requirements.txt` file.
- [ ] **Step 1.3**: Install core dependencies: `fastapi`, `uvicorn`, `langchain` (or `llama-index`), vector database client (e.g., `chromadb`), Google GenAI SDK (`google-generativeai`), and PDF parsing libraries (e.g., `PyMuPDF` or `pdfplumber`).
- [ ] **Step 1.4**: Set up environment variables (`.env`) to securely store API keys (i.e., `GEMINI_API_KEY`).

## Phase 2: Corpus Curation & Data Ingestion

**Goal**: Gather official documentation and populate the Vector Database.

- [ ] **Step 2.1**: Select HDFC as the target AMC and use the following scheme URLs:
  - https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth
  - https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth
  - https://groww.in/mutual-funds/hdfc-gold-etf-fund-of-fund-direct-plan-growth
  - https://groww.in/mutual-funds/hdfc-multi-cap-fund-direct-growth
  - https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth
- [ ] **Step 2.2**: Manually collect 15-25 official URLs (Factsheets, KIM, SID, AMFI/SEBI guidelines). Store these URLs and metadata in a configuration file (e.g., `sources.json`).
- [ ] **Step 2.3**: Develop the extraction scripts:
  - Write a PDF downloader/parser for scheme documents.
  - Write an HTML scraper for FAQ and guidance pages.
- [ ] **Step 2.4**: Implement the Chunking Strategy using Recursive Character Text Splitting. Ensure each chunk retains critical metadata (`source_url`, `last_updated`, `scheme_name`).
- [ ] **Step 2.5**: Generate embeddings for the chunks using a BGE embedding model (e.g., `BAAI/bge-small-en-v1.5`).
- [ ] **Step 2.6**: Load the embedded chunks and metadata into the local Vector Store (e.g., ChromaDB).
- [ ] **Step 2.7**: Set up a GitHub Actions workflow with a cron trigger (`0 5 * * *`) to run the data ingestion and vector store update scripts automatically every day at 10:30 AM IST.

## Phase 3: Core RAG Pipeline Construction

**Goal**: Build the retrieval and response generation logic.

- [ ] **Step 3.1**: Implement the Retriever class to query the Vector Store and return the top-$K$ most relevant chunks based on user input.
- [ ] **Step 3.2**: Configure the LLM client using the Google Gemini API (e.g., `gemini-1.5-flash`). Set `temperature = 0.0` to minimize hallucinations.
- [ ] **Step 3.3**: Design the strict RAG System Prompt:
  - Enforce the 3-sentence maximum limit.
  - Instruct the model to strictly use the provided context.
  - Instruct the model to respond with "I do not have this information" if the context is insufficient.
- [ ] **Step 3.4**: Build the synthesis function that takes the user query, retrieves context, queries the LLM, and attaches the citation (source URL and date) to the final output.

## Phase 4: Guardrails & Intent Classification

**Goal**: Enforce the "facts-only, no advice" constraints.

- [ ] **Step 4.1**: Implement an Intent Classifier (either via a fast LLM call or heuristics/keywords) to determine if a query is factual or advisory.
- [ ] **Step 4.2**: Develop the Refusal Handler. Create polite, standardized refusal templates for queries asking for advice, recommendations, or predictions.
- [ ] **Step 4.3**: Integrate the Guardrails into the main pipeline: Route queries to the Refusal Handler *before* they hit the RAG pipeline if classified as advisory.

## Phase 5: API Development

**Goal**: Expose the RAG engine via a RESTful API.

- [ ] **Step 5.1**: Initialize the FastAPI application.
- [ ] **Step 5.2**: Create the `/ask` endpoint that accepts a POST request containing the user's query.
- [ ] **Step 5.3**: Wire the `/ask` endpoint to the Guardrails and RAG Pipeline.
- [ ] **Step 5.4**: Ensure the API response payload is structured (e.g., `{ "answer": "...", "source_url": "...", "last_updated": "..." }`).

## Phase 6: User Interface Development

**Goal**: Build a minimal, compliant frontend for users to interact with the assistant.

- [ ] **Step 6.1**: Choose a lightweight UI framework (e.g., Streamlit, HTML/JS/Tailwind, or Gradio).
- [ ] **Step 6.2**: Implement the static UI elements: Welcome message, the visible disclaimer (*"Facts-only. No investment advice."*), and 3 clickable example questions.
- [ ] **Step 6.3**: Implement the chat interface to send queries to the FastAPI backend and display responses.
- [ ] **Step 6.4**: Ensure the UI renders the mandatory footer (`“Last updated from sources: <date>”`) and the clickable citation link beneath every generated answer.

## Phase 7: Testing & Evaluation

**Goal**: Validate the system against the success criteria.

- [ ] **Step 7.1**: Create a test suite of factual queries (e.g., expense ratios, exit loads) to verify accuracy and context retrieval.
- [ ] **Step 7.2**: Create a test suite of advisory/subjective queries (e.g., "Is this a good fund?") to verify the Refusal Handler triggers correctly.
- [ ] **Step 7.3**: Verify formatting constraints (max 3 sentences, 1 citation link, mandatory footer).

## Phase 8: Documentation & Deployment

**Goal**: Finalize deliverables and deploy the application.

- [ ] **Step 8.1**: Write the `README.md` containing setup instructions, the selected AMC/schemes, the architecture overview, and known limitations.
- [ ] **Step 8.2**: Dockerize the backend (and frontend, if applicable) using a `Dockerfile`.
- [ ] **Step 8.3**: Deploy the application to a chosen hosting platform (e.g., Render, Railway, Streamlit Community Cloud).
