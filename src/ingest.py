import json
import os
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
import fitz  # PyMuPDF for potential PDF sources

def load_sources(filepath: str):
    """Load the JSON file containing source URLs and metadata."""
    with open(filepath, 'r') as f:
        return json.load(f)

def extract_text_from_pdf(url: str) -> str:
    """Download a PDF into memory and extract its text."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        # Load PDF from bytes
        doc = fitz.open(stream=response.content, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        return text
    except Exception as e:
        print(f"Error extracting PDF from {url}: {e}")
        return ""

def extract_text_from_html(url: str) -> str:
    """Fetches and parses HTML content from a given URL."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove unwanted elements like scripts, styles, headers, footers
        for element in soup(['script', 'style', 'header', 'footer', 'nav', 'aside']):
            element.decompose()
            
        # Extract text and condense whitespace
        text = soup.get_text(separator=' ', strip=True)
        return text
    except Exception as e:
        print(f"Error extracting HTML from {url}: {e}")
        return ""

def process_sources_and_chunk(sources_file: str, output_file: str):
    """Reads sources, extracts text, chunks it, and saves the output."""
    sources = load_sources(sources_file)
    all_chunks = []
    
    # Step 2.4: Recursive Character Text Splitting
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    
    current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    for source in sources:
        print(f"Processing: {source['scheme_name']} ({source['source_url']})")
        
        # Step 2.3: Extraction Logic (differentiate PDF vs HTML)
        if source['source_url'].lower().endswith('.pdf'):
            text_content = extract_text_from_pdf(source['source_url'])
        else:
            text_content = extract_text_from_html(source['source_url'])
            
        if not text_content:
            print(f" -> Skipping (No text extracted)")
            continue
            
        # Create a single Langchain Document to hold the metadata
        doc = Document(
            page_content=text_content,
            metadata={
                "source_url": source["source_url"],
                "scheme_name": source["scheme_name"],
                "document_type": source.get("document_type", "Unknown"),
                "amc": source.get("amc", "Unknown"),
                "last_updated": current_date
            }
        )
        
        # Chunk the document
        chunks = text_splitter.split_documents([doc])
        print(f" -> Generated {len(chunks)} chunks.")
        all_chunks.extend(chunks)
        
    # Serialize chunks to JSON for the next step (Vector Store embedding)
    serialized_chunks = [
        {
            "page_content": chunk.page_content,
            "metadata": chunk.metadata
        }
        for chunk in all_chunks
    ]
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(serialized_chunks, f, ensure_ascii=False, indent=2)
        
    print(f"\nSuccessfully saved a total of {len(all_chunks)} chunks to {output_file}")
    return all_chunks

if __name__ == "__main__":
    # Define paths relative to the script location
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    SOURCES_FILE = os.path.join(DATA_DIR, 'sources.json')
    CHUNKS_FILE = os.path.join(DATA_DIR, 'chunks.json')
    
    if os.path.exists(SOURCES_FILE):
        process_sources_and_chunk(SOURCES_FILE, CHUNKS_FILE)
    else:
        print(f"Sources file not found at {SOURCES_FILE}. Please complete Step 2.2 first.")
