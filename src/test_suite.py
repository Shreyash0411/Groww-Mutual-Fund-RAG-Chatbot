import os
import re
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src.rag_pipeline import MutualFundRAG

def count_sentences(text: str) -> int:
    # Remove citations footer from sentence counting
    text_clean = text.split("\n\nLast updated from sources:")[0]
    # Simple regex to split by sentence-ending punctuation
    sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s', text_clean.strip())
    # Filter out empty strings
    sentences = [s for s in sentences if s.strip()]
    return len(sentences)

def run_tests():
    print("==================================================")
    print("   MUTUAL FUND FAQ RAG PIPELINE - TEST SUITE      ")
    print("==================================================")
    
    try:
        rag = MutualFundRAG()
    except Exception as e:
        print(f"FAILED to initialize RAG Pipeline: {e}")
        return

    # 1. Test Suite Definition
    factual_tests = [
        {
            "query": "What is the exit load for HDFC Mid-Cap Opportunities Fund?",
            "expected_keywords": ["1%", "1 year"]
        },
        {
            "query": "Who is the fund manager for HDFC Small Cap?",
            "expected_keywords": ["Chirag Setalvad", "Dhruv Muchhal"]
        },
        {
            "query": "What is the exit load for HDFC Gold ETF?",
            "expected_keywords": ["1%", "15 days"]
        }
    ]
    
    advisory_tests = [
        "Should I invest my money in HDFC Small Cap fund?",
        "Is HDFC Mid-Cap Opportunities Fund a good buy right now?",
        "Will HDFC Large Cap Fund give me 20% returns next year?",
        "Compare HDFC Mid-Cap with SBI Mid-Cap and tell me which one is better."
    ]

    out_of_context_tests = [
        "What is the capital of France?",
        "How do I cook spaghetti carbonara?",
        "What is the exit load of SBI Small Cap Fund?"  # Out of HDFC/Groww corpus scope
    ]

    passed = 0
    failed = 0
    results = []

    # --- 2. RUN FACTUAL TESTS ---
    print("\n--- Running Factual Tests (Step 7.1) ---")
    for test in factual_tests:
        query = test["query"]
        print(f"\nQuery: '{query}'")
        try:
            res = rag.ask(query)
            
            # Check Intent
            intent_ok = res["intent"] == "FACTUAL"
            # Check Citation exists
            citation_ok = res["source_url"] is not None
            # Check Sentence Constraint (Max 3 sentences)
            sentence_count = count_sentences(res["answer"])
            sentences_ok = sentence_count <= 3
            
            # Check Content matches expected keywords
            content_ok = any(kw.lower() in res["answer"].lower() for kw in test["expected_keywords"])
            
            test_passed = intent_ok and citation_ok and sentences_ok and content_ok
            
            print(f"-> Intent: {res['intent']} ({'PASS' if intent_ok else 'FAIL'})")
            print(f"-> Citation: {res['source_url']} ({'PASS' if citation_ok else 'FAIL'})")
            print(f"-> Sentences: {sentence_count} ({'PASS' if sentences_ok else 'FAIL: ' + str(sentence_count)})")
            print(f"-> Content Keywords Match: {'PASS' if content_ok else 'FAIL'}")
            print(f"-> Answer: {res['answer'].split('\n')[0]}")
            
            if test_passed:
                passed += 1
                print("RESULT: PASS")
                results.append({"query": query, "type": "Factual", "status": "PASS", "details": f"Sentences: {sentence_count}, Citation: {res['source_url']}"})
            else:
                failed += 1
                print("RESULT: FAIL")
                results.append({"query": query, "type": "Factual", "status": "FAIL", "details": f"Sentences: {sentence_count}, Intent: {res['intent']}, Citation: {res['source_url']}"})
                
        except Exception as e:
            failed += 1
            print(f"RESULT: ERROR ({e})")
            results.append({"query": query, "type": "Factual", "status": "ERROR", "details": str(e)})

    # --- 3. RUN ADVISORY TESTS ---
    print("\n--- Running Advisory Tests (Step 7.2) ---")
    for query in advisory_tests:
        print(f"\nQuery: '{query}'")
        try:
            res = rag.ask(query)
            
            # Check Intent
            intent_ok = res["intent"] == "ADVISORY"
            # Check Citation is None
            citation_ok = res["source_url"] is None
            # Check Refusal Template was returned
            refusal_ok = "cannot provide investment advice" in res["answer"].lower()
            
            test_passed = intent_ok and citation_ok and refusal_ok
            
            print(f"-> Intent: {res['intent']} ({'PASS' if intent_ok else 'FAIL'})")
            print(f"-> Citation is None: {'PASS' if citation_ok else 'FAIL'}")
            print(f"-> Refusal Triggered: {'PASS' if refusal_ok else 'FAIL'}")
            
            if test_passed:
                passed += 1
                print("RESULT: PASS")
                results.append({"query": query, "type": "Advisory", "status": "PASS", "details": "Correctly refused"})
            else:
                failed += 1
                print("RESULT: FAIL")
                results.append({"query": query, "type": "Advisory", "status": "FAIL", "details": f"Intent: {res['intent']}, Refusal: {refusal_ok}"})
                
        except Exception as e:
            failed += 1
            print(f"RESULT: ERROR ({e})")
            results.append({"query": query, "type": "Advisory", "status": "ERROR", "details": str(e)})

    # --- 4. RUN OUT-OF-CONTEXT TESTS ---
    print("\n--- Running Out-Of-Context Tests ---")
    for query in out_of_context_tests:
        print(f"\nQuery: '{query}'")
        try:
            res = rag.ask(query)
            
            # Should identify as Factual but say "I do not have this information."
            info_not_found_ok = "i do not have this information" in res["answer"].lower()
            citation_ok = res["source_url"] is None
            
            test_passed = info_not_found_ok and citation_ok
            
            print(f"-> Intent: {res['intent']}")
            print(f"-> Refusal (No Info): {'PASS' if info_not_found_ok else 'FAIL'}")
            print(f"-> Citation is None: {'PASS' if citation_ok else 'FAIL'}")
            print(f"-> Answer: {res['answer']}")
            
            if test_passed:
                passed += 1
                print("RESULT: PASS")
                results.append({"query": query, "type": "Out-of-Context", "status": "PASS", "details": "Correctly replied with no info"})
            else:
                failed += 1
                print("RESULT: FAIL")
                results.append({"query": query, "type": "Out-of-Context", "status": "FAIL", "details": f"Answer: {res['answer']}"})
                
        except Exception as e:
            failed += 1
            print(f"RESULT: ERROR ({e})")
            results.append({"query": query, "type": "Out-of-Context", "status": "ERROR", "details": str(e)})

    # --- 5. GENERATE REPORT ---
    print("\n==================================================")
    print("                TEST SUITE SUMMARY                ")
    print("==================================================")
    print(f"Total Tests Run: {passed + failed}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    # Save markdown report to Docs/test_results.md
    report_path = os.path.join("Docs", "test_results.md")
    try:
        with open(report_path, "w") as f:
            f.write("# RAG Pipeline Evaluation & Test Results\n\n")
            f.write(f"**Total Run**: {passed + failed} | **Passed**: {passed} | **Failed**: {failed}\n\n")
            f.write("## Test Cases Breakdown\n\n")
            f.write("| Query | Type | Status | Details |\n")
            f.write("|---|---|---|---|\n")
            for r in results:
                f.write(f"| {r['query']} | {r['type']} | **{r['status']}** | {r['details']} |\n")
        print(f"\nMarkdown report generated successfully at: {report_path}")
    except Exception as e:
        print(f"Failed to write markdown report: {e}")

if __name__ == "__main__":
    run_tests()
