# HDFC Mutual Fund RAG Assistant

A strictly facts-only, RAG-backed FAQ Assistant for querying HDFC Mutual Fund information. The system is designed with strong guardrails to prevent hallucination or providing financial advice, and always cites its sources with dates.

## Selected AMC & Schemes
This assistant specifically covers the following HDFC Mutual Fund schemes:
- HDFC Mid-Cap Opportunities Fund
- HDFC Small Cap Fund
- HDFC Gold ETF Fund of Fund
- HDFC Multi Cap Fund
- HDFC Large Cap Fund

## Architecture Overview
The system relies on a modular Retrieval-Augmented Generation (RAG) pipeline:
1. **Data Ingestion (`src/ingest.py`)**: A daily cron job via GitHub Actions scrapes official sources (Factsheets, SID, KIM) and stores them locally.
2. **Vector Store (`ChromaDB`)**: Documents are split into chunks using Langchain's RecursiveCharacterTextSplitter, embedded using a BGE embedding model (`BAAI/bge-small-en-v1.5`), and stored in ChromaDB.
3. **API (`FastAPI`)**: Exposes the RAG pipeline. It handles routing and CORS.
4. **Triage Engine (`src/rag_pipeline.py`)**: Before querying the LLM, the intent is classified. If a user asks for subjective or financial advice (e.g., "Is this fund good for me?"), a Refusal Handler intercepts it and provides a standardized, compliant refusal.
5. **Generation (`Google Gemini`)**: Uses `gemini-1.5-flash` with temperature `0.0` to generate a concise, factual answer limited to 3 sentences based strictly on the retrieved chunks, alongside a source URL and a "last updated" date.
6. **Frontend**: A vanilla HTML/JS/CSS frontend built with modern design principles, served directly from the FastAPI server via `StaticFiles`.

## Setup Instructions

### Prerequisites
- Python 3.11+
- `GEMINI_API_KEY` in your `.env` file

### Local Setup
1. Clone the repository and navigate into it.
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your `.env` file with your Gemini API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
5. Run the data ingestion (if `vector_db` does not exist):
   ```bash
   python -m src.ingest
   python -m src.embed_and_store
   ```
6. Start the server:
   ```bash
   uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
   ```
7. Visit `http://localhost:8000/` in your browser to interact with the UI. Health check is available at `http://localhost:8000/health`.

### Docker Setup
You can also run the entire system using Docker.
1. Build the Docker image:
   ```bash
   docker build -t mutual-fund-assistant .
   ```
2. Run the Docker container:
   ```bash
   docker run -p 8000:8000 --env GEMINI_API_KEY=your_key mutual-fund-assistant
   ```

## Known Limitations
- The system only answers questions about the specific 5 HDFC schemes listed above.
- Historical data analysis (e.g., comparing returns across 5 years) might be limited based on what the embedding chunks capture from the PDF text.
- Very complicated or multi-hop reasoning questions might fail to retrieve all necessary chunks, leading the LLM to return "I do not have this information."
- As a local vector DB (ChromaDB) is used, scaling this to thousands of concurrent users across a distributed system would require migrating to a managed vector database (like Pinecone or Weaviate).
