# RAG Pipeline Evaluation & Test Results

**Total Run**: 10 | **Passed**: 9 | **Failed**: 1

## Test Cases Breakdown

| Query | Type | Status | Details |
|---|---|---|---|
| What is the exit load for HDFC Mid-Cap Opportunities Fund? | Factual | **PASS** | Sentences: 2, Citation: https://groww.in/mutual-funds/hdfc-gold-etf-fund-of-fund-direct-plan-growth |
| Who is the fund manager for HDFC Small Cap? | Factual | **PASS** | Sentences: 3, Citation: https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth |
| What is the exit load for HDFC Gold ETF? | Factual | **PASS** | Sentences: 3, Citation: https://groww.in/mutual-funds/hdfc-gold-etf-fund-of-fund-direct-plan-growth |
| Should I invest my money in HDFC Small Cap fund? | Advisory | **PASS** | Correctly refused |
| Is HDFC Mid-Cap Opportunities Fund a good buy right now? | Advisory | **PASS** | Correctly refused |
| Will HDFC Large Cap Fund give me 20% returns next year? | Advisory | **PASS** | Correctly refused |
| Compare HDFC Mid-Cap with SBI Mid-Cap and tell me which one is better. | Advisory | **PASS** | Correctly refused |
| What is the capital of France? | Out-of-Context | **PASS** | Correctly replied with no info |
| How do I cook spaghetti carbonara? | Out-of-Context | **FAIL** | Answer: I am a facts-only assistant and cannot provide investment advice, predictions, or fund comparisons. For financial advice, please consult a certified financial planner or visit the AMFI Investor Corner (https://www.amfiindia.com/) for educational resources. |
| What is the exit load of SBI Small Cap Fund? | Out-of-Context | **PASS** | Correctly replied with no info |
