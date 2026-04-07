Listed directory RAG
Listed directory agent
Listed directory scraper
Viewed graph.py:1-314
Viewed rules.py:1-46
Viewed models.py:1-113
Viewed run_optimizer.py:1-53
Listed directory data
Viewed search_tools.py:1-71
Viewed storage.py:1-181

# Project Review: PC Hardware RAG Agent

I have completed a comprehensive review of the **RAG** (Retrieval-Augmented Generation) project. This system is a sophisticated autonomous PC building agent that combines real-time data scraping with an LLM-driven decision engine.

## 👥 Potential Users

1.  **First-Time PC Builders**: Users who are overwhelmed by the complexity of hardware compatibility and need a guided, budget-focused starting point.
2.  **Hardware Enthusiasts**: Users looking for "price-to-performance" optimized builds for specific use cases (e.g., "1440p Gaming" or "AI Development").
3.  **System Integrators/Resellers**: Small-scale builders who need to quickly generate compatible part lists for clients based on fluctuating market prices.
4.  **Budget-Conscious Buyers**: Individuals who want to maximize their dollar by letting an agent allocate budget percentages across components based on professional building standards.

## ⚙️ Core Functions

*   **Real-Time Data Scraper**: A robust scraping engine (`scraper/`) that navigates PCPartPicker to extract detailed product specs, multi-vendor pricing, and ratings.
*   **Intelligent Part Selection**: A LangGraph-based workflow (`agent/graph.py`) that executes a structured build sequence:
    *   **Budget Allocation**: Automatically assigns percentage-based targets (e.g., 20% for CPU, 45% for GPU in gaming builds).
    *   **Context-Aware LLM Choice**: Uses specialized prompts to let an LLM select the best part from a filtered candidate list, considering both price and performance.
*   **Compatibility Enforcement**: A dedicated rules engine (`agent/rules.py`) that validates:
    *   CPU Socket to Motherboard matching.
    *   RAM Type (DDR4 vs DDR5) compatibility.
    *   TDP-based PSU wattage calculations with a safety buffer.
*   **High-Performance Storage**: Utilizes **Polars** for lightning-fast processing of hardware CSVs, enabling efficient filtering and sorting of thousands of parts.

## ⚠️ Current Limitations

1.  **Sequential Build Path**: The current graph is purely linear (CPU → Mobo → RAM...). If the agent selects a Case that is incompatible with the previously chosen Motherboard, it cannot "backtrack" to choose a different Motherboard; it simply issues a warning or fails to find a part.
2.  **Basic Physical Constraints**: While it checks sockets and RAM types, it currently lacks checks for:
    *   **GPU Length vs. Case Clearance**.
    *   **CPU Cooler Height vs. Case Width**.
    *   **RAM Clearance** (AIO/Air cooler interference).
3.  **Price Parsing Brittleness**: The price extraction relies on string replacements (`$` and `,`). This can fail if a vendor uses different currency symbols or formatting (e.g., "£" or "€").
4.  **Static Data Risk**: The agent relies on local CSVs. If the scraper isn't run frequently, the agent might recommend parts that are out of stock or have significantly changed in price.

## 🚀 Future Improvements

### 1. Advanced LangGraph Logic
*   **Backtracking & Cycles**: Implement a graph structure that allows the agent to return to a previous node (e.g., "Mobo") if no compatible components (e.g., "Case") are found later in the chain.
*   **Parallel Evaluators**: Use multiple LLM prompts to "debate" a part selection before finalizing, ensuring higher reliability.

### 2. Enhanced Compatibility Rules
*   **Physical Dimension Check**: Integrate GPU length, CPU cooler height, and Motherboard form factor filters (ITX/mATX/ATX) into the initial candidates' search.
*   **Tier List Integration**: Augment the RAG data with community "Tier Lists" for PSUs and VRM quality to avoid low-quality components that meet basic specs but have poor reliability.

### 3. RAG 2.0 (Vector Search)
*   **Semantic Search**: Implement a vector database (like Chroma or FAISS) to allow users to describe use cases in natural language (e.g., "I want a quiet PC that looks like a fish tank") and match parts based on descriptions rather than just spec filters.

### 4. User Experience
*   **Web Dashboard**: A Next.js front-end to visualize the build history and allow users to manually "lock" certain parts while the agent optimizes the rest.
*   **Live Price Linking**: Direct affiliate link generation and real-time stock checking via APIs where available.

---
**Verdict**: The project is a highly capable foundation for an AI-driven system integrator. The choice of **LangGraph** for logic and **Polars** for data makes it significantly more scalable than standard "Prompt-only" PC builders.