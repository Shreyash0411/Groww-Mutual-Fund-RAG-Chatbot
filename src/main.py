import os
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Import our modular RAG pipeline
from src.rag_pipeline import MutualFundRAG

# Step 5.1: Initialize the FastAPI application
app = FastAPI(
    title="Mutual Fund FAQ Assistant API",
    description="A strictly facts-only, RAG-backed API for querying mutual fund information.",
    version="1.0.0"
)

# Add CORS middleware so a frontend UI can easily communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the RAG engine globally so it doesn't reload on every request
try: # Reload trigger
    print("Booting up the Triage Engine and RAG Pipeline...")
    rag_engine = MutualFundRAG()
    print("Pipeline initialized successfully!")
except Exception as e:
    print(f"Warning: Failed to initialize RAG pipeline. Ensure ChromaDB is built. Error: {e}")
    rag_engine = None

# Pydantic models for structured requests and responses
class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str
    source_url: str | None = None
    last_updated: str | None = None
    intent: str | None = None

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "message": "Mutual Fund FAQ Assistant API is running."}

# Step 5.2: Create the /ask endpoint that accepts a POST request
@app.post("/ask", response_model=QueryResponse)
def ask_question(request: QueryRequest):
    """
    Accepts a user query, routes it through the triage engine and RAG pipeline,
    and returns a strictly factual response with citations.
    """
    if not rag_engine:
        raise HTTPException(status_code=500, detail="The RAG Pipeline is offline or failed to initialize.")
        
    if not request.query or request.query.strip() == "":
        raise HTTPException(status_code=400, detail="The query string cannot be empty.")
        
    try:
        # Step 5.3: Wire the /ask endpoint to the Guardrails and RAG Pipeline
        result = rag_engine.ask(request.query)
        
        # Step 5.4: Ensure the API response payload is highly structured
        return QueryResponse(
            answer=result.get("answer", "An error occurred while generating the answer."),
            source_url=result.get("source_url"),
            last_updated=result.get("last_updated"),
            intent=result.get("intent")
        )
    except Exception as e:
        print(f"Error during query execution: {e}")
        raise HTTPException(status_code=500, detail="An internal server error occurred while processing the request.")

# Mount the frontend directory as static files
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    # Entry point to run the application using uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
