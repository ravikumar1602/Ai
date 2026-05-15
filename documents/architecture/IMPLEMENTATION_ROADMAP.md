# Implementation Roadmap

## Phase 1 - Core Runtime Foundation (Completed)
- Add runtime config, model router, event bus, service registry.
- Add world model persistence.

## Phase 2 - Hybrid + Graph RAG (Completed)
- Replace monolithic RAG with staged pipeline:
  - Query expansion
  - Dense retrieval
  - Sparse BM25 retrieval
  - Graph retrieval
  - Reranking
  - Compression
  - Verification
- Preserve existing `get_rag_system()` compatibility.

## Phase 3 - Multi-Agent Ecosystem (Completed)
- Add orchestrator and master agent.
- Add specialist agents:
  - reasoning, retrieval, memory, verification, planning
  - vision, coding, research, finance, automation
  - edith, friday, ultron, vision_ai

## Phase 4 - Emotional Intelligence (Completed)
- Add mood classifier and emotion detector.
- Add personality switching and tone adaptation.
- Add emotional/relationship memory.

## Phase 5 - Automation + Vision + Streaming (Completed)
- Add workflow engine and autonomous task execution runtime.
- Add advanced vision pipeline integration hooks.
- Add realtime thinking/token streaming modules.

## Phase 6 - Frontend HUD (Completed)
- Add Next.js TypeScript HUD scaffold with:
  - Three.js particle field
  - Agent graph view
  - Thinking stream panel
  - Confidence meter

## Phase 7 - Infrastructure (Completed)
- Add Docker backend + HUD images.
- Add Compose stack with PostgreSQL, Redis, Qdrant, Neo4j, Kafka.
- Add initial SQL schema bootstrap.

## Phase 8 - Operational Hardening (Next)
1. Add full integration tests across `/ws` + `/agentic`.
2. Add retries/circuit breakers for provider calls.
3. Add role-based command policies for automation actions.
4. Add CI pipelines for lint, type check, and smoke startup.
