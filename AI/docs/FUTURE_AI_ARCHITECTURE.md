# SafarGo Future AI Architecture Plan

**Status:** `PLANNED` (no ML model is trained and no external AI provider is connected yet).

## 1. Target Orchestration Mix (Architectural Target)
- **50% SafarGo-owned travel intelligence:** RAG over `AI Data/Verified/`, ranking/recommendation models, budget estimator, seasonal rules.
- **25% External AI Provider 1:** Complex natural-language itinerary synthesis & reasoning.
- **25% External AI Provider 2:** Secondary diversity, cross-verification, and automatic fallback.

## 2. Planned Components
1. **Travel Knowledge Base & RAG (`AI/Knowledge/`):** Chunk verified permanent knowledge (`AI Data/Verified/`), embed with open-weight embeddings, retrieve grounded citations for every response.
2. **Personalized Recommendations (`AI/Models/`):** Hybrid content + preference scoring using only **explicitly consented, anonymized** user preference vectors.
3. **Budget Estimation:** Feature-based estimator separating static base bands (`travel_destination.schema.json`) from volatile live fares (`dynamic_travel_data.schema.json`).
4. **Itinerary Generation:** Constraint-aware planner respecting duration, travel pace, season, opening hours, and geographic proximity.
5. **Independent Open-Weight LLMs & Fine-Tuning:** Start with RAG over small quantized open-weight models; fine-tune later only after `AI Data/Training/` holds legally cleared, human-verified examples.
6. **External AI Provider Adapters (`AI/Providers/`):** Server-side only, behind `ExternalAIProvider`, with strict timeouts, cost caps, and zero client-side API keys.
7. **Response Verification & Hallucination Prevention:** Cross-check generated destinations, coordinates, and prices against `AI Data/Verified/`; tag unverified outputs explicitly.
8. **Provider Fallback & Travel-Domain Restrictions:** On provider failure or quota exhaustion, fall back Provider 1 ↔ Provider 2 ↔ grounded RAG summary. Reject off-domain prompts outside travel planning.
9. **Accuracy Evaluation (`AI/Evaluation/`):** Measure grounding rate, factual precision, itinerary feasibility, latency, and per-request cost on `AI Data/Evaluation/`.
10. **Operating Cost Optimization:** Cache repeated destination queries, route simple factual lookups to local RAG first, and reserve external APIs for open-ended reasoning.

## 3. Authorized Anonymized Backend Feedback Policy
No live Firebase connection exists in `AI/`. In the future, backend data may feed AI evaluation/recommendations **only** after:
- Explicit user consent.
- Stripping all UIDs, emails, phone numbers, emergency contacts, payment records, booking references, and precise home/live locations.
- Exporting aggregated, k-anonymized summaries into an authorized pipeline outside operational Firestore collections.
