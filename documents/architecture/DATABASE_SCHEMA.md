# Database Schema Overview

## PostgreSQL
- `memory_events`: normalized long-term memory records
- `conversation_turns`: chat session history
- `task_runs`: orchestration job state and outputs
- `emotional_signals`: mood and confidence telemetry

## SQLite (Local Fallback/Edge)
- `memory/memory_fabric.db`: resilient local memory
- `memory/world_model.db`: world entities and relationships
- `memory/docs_registry.db`: ingested document registry
- `server/devices.db`: approved mobile devices
- `logs/agent.db`: feature usage analytics

## Qdrant
- Collection: `jarvis_hybrid_docs`
- Purpose: dense vector retrieval (BGE-style embedding vectors)

## Neo4j
- Entity nodes and inferred relationships
- Used for Graph RAG neighbor expansion and relationship memory

## Redis
- Session and short-term cache window
- Eventual use for distributed locks and ephemeral queues

## Kafka
- Planned for high-volume cross-service event fan-out
- Current codebase includes bootstrap config and connector placement
