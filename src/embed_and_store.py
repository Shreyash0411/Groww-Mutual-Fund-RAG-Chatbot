import os
import json
from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from langchain_community.vectorstores import Chroma

def load_chunks(filepath: str):
    """Load chunked documents from JSON and convert to LangChain Document objects."""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    docs = []
    for item in data:
        docs.append(Document(page_content=item["page_content"], metadata=item["metadata"]))
    return docs

def create_vector_store(chunks, persist_dir):
    """Generates BGE embeddings and stores them in a local ChromaDB instance."""
    print("Initializing BGE Embedding model (BAAI/bge-small-en-v1.5)...")
    
    # Step 2.5: Generate embeddings using BGE model
    model_name = "BAAI/bge-small-en-v1.5"
    model_kwargs = {'device': 'cpu'} # Change to 'cuda' if running on a machine with a GPU
    encode_kwargs = {'normalize_embeddings': True} # True allows for cosine similarity calculations
    
    embeddings = HuggingFaceBgeEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs,
        query_instruction="Represent this sentence for searching relevant passages: "
    )
    
    print(f"Creating/Updating ChromaDB vector store at: {persist_dir}")
    
    # Step 2.6: Load the embedded chunks and metadata into the local Vector Store (ChromaDB)
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir
    )
    
    # Persist the database to disk (this may happen automatically in newer Chroma versions,
    # but we call it explicitly if available to guarantee it saves).
    if hasattr(vectorstore, 'persist'):
        vectorstore.persist()
        
    print(f"\nSuccessfully stored {len(chunks)} embedded chunks into ChromaDB at {persist_dir}!")
    return vectorstore

if __name__ == "__main__":
    # Define absolute paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    CHUNKS_FILE = os.path.join(DATA_DIR, 'chunks.json')
    CHROMA_DIR = os.path.join(DATA_DIR, 'chroma_db')
    
    if os.path.exists(CHUNKS_FILE):
        print(f"Loading chunks from {CHUNKS_FILE}...")
        docs = load_chunks(CHUNKS_FILE)
        
        if len(docs) == 0:
            print("Error: chunks.json is empty. Ensure ingest.py successfully extracted data.")
        else:
            create_vector_store(docs, CHROMA_DIR)
    else:
        print(f"Error: {CHUNKS_FILE} not found. You must run the ingestion script (Step 2.3 & 2.4) first.")
