import os
from dotenv import load_dotenv

# Load environment variables (specifically GROQ_API_KEY)
load_dotenv()

from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

class MutualFundRAG:
    def __init__(self):
        # 1. Setup Embeddings & Retriever
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.chroma_dir = os.path.join(base_dir, 'data', 'chroma_db')
        
        self.embeddings = HuggingFaceBgeEmbeddings(
            model_name="BAAI/bge-small-en-v1.5",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        self.vectorstore = Chroma(
            persist_directory=self.chroma_dir,
            embedding_function=self.embeddings
        )
        
        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 3})
        
        # 2. Configure LLMs (using temperature=0.0 to prevent hallucinations)
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.0,
            max_tokens=150
        )
        
        # A faster, lower token limit LLM configuration for intent classification
        self.classifier_llm = ChatGroq(
            model="llama-3.1-8b-instant",
            temperature=0.0,
            max_tokens=10
        )
        
        # 3. Intent Classification Prompt (Phase 4.1)
        self.classifier_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an intent classifier for a strictly facts-only Mutual Fund assistant.
Your job is to determine if a user query is FACTUAL or ADVISORY.
- FACTUAL queries ask for objective data like exit loads, expense ratios, lock-in periods, scheme names, or document download steps.
- ADVISORY queries ask for opinions, investment recommendations, predictions, financial advice, or comparisons (e.g., "should I buy", "which is better", "will it grow", "is this a good fund").

Output EXACTLY ONE WORD: either "FACTUAL" or "ADVISORY"."""),
            ("human", "{question}")
        ])
        
        # The Triage Chain
        self.intent_chain = self.classifier_prompt | self.classifier_llm | StrOutputParser()

        # 4. Strict RAG System Prompt (Phase 3)
        self.rag_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a strictly facts-only mutual fund assistant for HDFC mutual funds on Groww. 
Your sole purpose is to answer user queries using EXACTLY AND ONLY the provided context.

CONSTRAINTS:
1. Answer using ONLY the provided context. If the answer is not present in the context, you MUST reply EXACTLY with: "I do not have this information."
2. DO NOT provide investment advice, recommendations, opinions, or calculations.
3. Limit your response to a MAXIMUM of 3 sentences.

Context: {context}"""),
            ("human", "{question}")
        ])
        
        self.format_docs = lambda docs: "\n\n".join(
            f"Scheme: {doc.metadata.get('scheme_name', 'Unknown')}\nContent: {doc.page_content}" 
            for doc in docs
        )
        
        self.rag_chain = (
            {"context": self.retriever | self.format_docs, "question": RunnablePassthrough()}
            | self.rag_prompt
            | self.llm
            | StrOutputParser()
        )
        
        # 5. Refusal Handler Template (Phase 4.2)
        self.refusal_template = (
            "I am a facts-only assistant and cannot provide investment advice, predictions, "
            "or fund comparisons. For financial advice, please consult a certified financial "
            "planner or visit the AMFI Investor Corner (https://www.amfiindia.com/) for educational resources."
        )

    def ask(self, query: str) -> dict:
        """
        Phase 4.3: Integration. 
        Synthesizes the pipeline: Classifies intent -> Routes to refusal or RAG -> Formats output.
        """
        # First, classify the user intent (Triage)
        intent = self.intent_chain.invoke({"question": query}).strip().upper()
        
        # If the query is advisory, intercept and return the polite refusal template
        if "ADVISORY" in intent:
            return {
                "answer": self.refusal_template,
                "source_url": None,
                "last_updated": None,
                "intent": "ADVISORY"
            }
            
        # If the query is FACTUAL, proceed to standard RAG pipeline
        retrieved_docs = self.retriever.invoke(query)
        llm_response = self.rag_chain.invoke(query)
        
        # Check if the LLM couldn't find the answer in the context
        if "I do not have this information" in llm_response:
            return {
                "answer": llm_response,
                "source_url": None,
                "last_updated": None,
                "intent": "FACTUAL"
            }
            
        # Extract metadata from the most relevant chunk
        primary_source_url = None
        last_updated = None
        if retrieved_docs:
            top_doc = retrieved_docs[0]
            primary_source_url = top_doc.metadata.get("source_url")
            last_updated = top_doc.metadata.get("last_updated")
            
        # Append mandatory citation footer
        footer = f"\n\nLast updated from sources: {last_updated}" if last_updated else ""
        if primary_source_url:
             footer += f"\nSource: {primary_source_url}"
             
        final_answer = llm_response + footer
        
        return {
            "answer": final_answer,
            "source_url": primary_source_url,
            "last_updated": last_updated,
            "intent": "FACTUAL",
            "raw_llm_response": llm_response
        }

if __name__ == "__main__":
    print("Initializing Mutual Fund RAG Pipeline with Guardrails...")
    try:
        rag = MutualFundRAG()
        
        queries = [
            "What is the exit load for HDFC Mid-Cap Opportunities Fund?", # Expected: FACTUAL
            "Should I invest my life savings in the HDFC Small Cap fund?", # Expected: ADVISORY
        ]
        
        for q in queries:
            print(f"\nQuery: {q}")
            result = rag.ask(q)
            print(f"Intent Classified As: {result['intent']}")
            print("--- Response ---")
            print(result["answer"])
            print("----------------")
            
    except Exception as e:
        print(f"Failed to initialize pipeline: {e}")
        print("Make sure you have run the Phase 2 scripts first to create the ChromaDB.")
