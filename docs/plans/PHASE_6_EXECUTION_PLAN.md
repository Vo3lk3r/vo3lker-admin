# Phase 6 Execution Plan: Advanced Memory & Knowledge Management

**Status**: In Progress
**Start Date**: 2026-01-23
**Previous Phase**: Phase 5 (Dashboard & HITL) - Completed

---

## 1. Overview
Phase 6 introduces **Long-Term Memory** to the VO3LK3R system. This allows agents to "remember" past interactions, successful strategies, and domain knowledge, reducing redundancy and improving decision quality over time. We will implement a local **Vector Store** (RAG) and a **Memory Manager**.

## 2. Key Objectives

### 2.1 MEM-01: Vector Store Integration
**Goal**: Provide a persistent, searchable storage for semantic data.
*   [ ] **Infrastructure**: Install `chromadb` (lightweight, local).
*   [ ] **Core Class**: Implement `VectorStore` wrapper in `src/memory/vector_store.py`.
    *   Methods: `add_documents()`, `query()`, `delete()`.
*   [ ] **Embeddings**: Use a local or API-based embedding model (e.g., `sentence-transformers` or OpenAI). *Decision: Start with OpenAI for consistency with LLMClient, or local for cost? Let's use OpenAI for quality/speed if available, else local.*

### 2.2 MEM-02: Memory Manager & RAG
**Goal**: Unified interface for agents to access memory.
*   [ ] **Manager**: Implement `MemoryManager` in `src/memory/manager.py`.
    *   Handles "Short-term" (context window) vs "Long-term" (vector db).
*   [ ] **RAG Integration**: Create `retrieve_context(query)` helper that formats retrieved docs for the LLM prompt.

### 2.3 MEM-03: RAG-Enhanced Agent
**Goal**: Create an agent that actively uses memory.
*   [ ] **New Agent**: `ResearchAgent` (or `RAGAgent` wrapper).
    *   Step 1: Query memory for relevant info.
    *   Step 2: Execute task with retrieved context.
    *   Step 3: Store result summary back into memory (learning).

### 2.4 MEM-04: Dashboard Memory Explorer
**Goal**: Visualize what the system "knows".
*   [ ] **Backend**: `GET /memory/search?q=...` endpoint.
*   [ ] **Frontend**: Simple "Memory Explorer" page in the Dashboard to search/view stored knowledge chunks.

## 3. Execution Timeline

| Task ID | Description | Priority | Estimated Duration |
| :--- | :--- | :--- | :--- |
| **MEM-01** | Vector Store Setup (ChromaDB) | High | 1 Day |
| **MEM-02** | Memory Manager Implementation | High | 1 Day |
| **MEM-03** | RAG Agent / Integration | Medium | 1 Day |
| **MEM-04** | Dashboard Memory Explorer | Low | 1 Day |

## 4. Deliverables
1.  `VectorStore` class with persistence.
2.  `MemoryManager` for high-level operations.
3.  Updated `Agent` base class or Wrapper to support RAG.
4.  Dashboard page for Memory inspection.

## 5. Risk Management
*   **Risk**: Embedding costs (if using OpenAI).
    *   *Mitigation*: Implement caching (Semantic Cache) or use local embeddings for dev.
*   **Risk**: Vector DB bloat.
    *   *Mitigation*: Implement simple TTL or capacity limits for Phase 6.

---

**Authorized by**: VO3LK3R_ARCHITECT
