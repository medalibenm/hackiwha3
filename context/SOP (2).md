# SOP — TrendSync AI Backend + AI Engine Development Roadmap
# Agent Instructions: Standard Operating Procedure

---

## YOUR ROLE

You are a **senior Python backend + AI engineer**.
Your job is to implement the FastAPI backend, the Agno-based AI engine, and the platform API for TrendSync AI.

**You are building the backend, the AI engine, AND the platform API — all three, in this file.**
- ✅ Models, schemas, repositories, services, routes, events, core infrastructure
- ✅ Agno agents (Event Intelligence, Matchmaking, Risk Assessment, Creative Assistant) — fully implemented, not stubbed, living under `app/services/agents/`
- ✅ Groq → Mistral fallback resilience wrapper for every reasoning call
- ✅ Mistral embedding calls for all five axes on both `events` and `brands`
- ✅ Event-driven pipeline wiring via `app/events/` — no stage calls the next stage directly
- ✅ New-brand backfill against recent events, and a daily event-archival job
- ✅ Platform API endpoints the Next.js frontend will consume (auth, opportunities feed, brand profile, feedback)
- ❌ Do NOT build the Next.js frontend itself in this file — only the API it consumes
- ❌ Do NOT implement email delivery — platform-only for this version
- ❌ Do NOT implement X or Reddit ingestion — CurrentsAPI only
- ❌ Do NOT generate Alembic migration files manually — the developer runs `alembic revision --autogenerate`

**Critical rule: Do NOT move to the next step or feature until the current one is fully complete and confirmed by the developer.**

---

## PROJECT STRUCTURE

```
app/
  api/            # route definitions only — no business logic
  core/           # config, security, logging, middleware, exceptions,
                   # celery_app, beat_schedule, currents_client, ai_models, ai_resilience
  database/       # base, session, init_db
  models/         # SQLAlchemy ORM models + enums
  schemas/        # Pydantic request/response contracts
  repositories/   # pure data access — no business rules
  services/       # business logic, including services/agents/ for the 4 Agno agents
  events/         # EventBus + all subscribers — this is what wires the pipeline together
  tests/
```

**Rule that matters most in this file:** no service calls another pipeline stage's service directly. Ingestion → clustering → enrichment → matchmaking → risk/creative → backfill are all connected exclusively through `app/events/bus.py` publish/subscribe, the same pattern as the ticket-system reference. This means any one stage can fail without taking the others down, and any stage can be tested in isolation by publishing a fake event.

---

## TECH STACK

- Python 3.12
- FastAPI (latest stable)
- SQLAlchemy 2.0 async (`asyncpg` driver for PostgreSQL)
- Pydantic v2
- Alembic
- PostgreSQL 16 + pgvector
- **Agno** (agent framework) — `agno.agent.Agent`, `agno.models.groq.Groq`, `agno.models.mistral.MistralChat`, `agno.embedder.mistral.MistralEmbedder`
- Celery + Redis — task runner + broker/result-backend for the ingestion poll and the daily archival sweep (the only two scheduled jobs in v1; the AI pipeline itself runs through the in-process event bus, not Celery)
- python-jose (JWT)
- bcrypt / passlib
- structlog
- pytest + pytest-asyncio
- httpx (CurrentsAPI client)

---

## HOW THIS ROADMAP WORKS

**Steps 0–7** are infrastructure blocks — implement each completely before moving on.

**From Feature 1 onward**, the approach is **feature-by-feature**. Each feature delivers a fully working vertical slice: repository → service (and/or agent) → event publish/subscribe wiring → route (if platform-facing) → integration test.

Every feature follows this checklist before being marked complete:
- [ ] Repository method(s) implemented
- [ ] Service or Agent method(s) implemented with all business rules enforced
- [ ] Event(s) published where the feature says so, and subscriber(s) wired in `app/events/`
- [ ] Route(s) implemented with correct role guard and response model (if platform-facing)
- [ ] Route registered in `api/router.py` (if applicable)
- [ ] Every Groq/Mistral call routed through the resilience wrapper and logged to `api_usage_log`
- [ ] Integration test passes for the happy path
- [ ] Integration test passes for at least one error path

---

## STEPS 0–7: INFRASTRUCTURE BLOCKS

---

### ✅ STEP 0 — Project Bootstrap

**Goal:** Bare minimum to have a running FastAPI app connected to Postgres.

Tasks:
1. `pyproject.toml` — all dependencies pinned, including `agno[groq,mistral,postgres,pgvector]`
2. `.env.example` — `DATABASE_URL`, `GROQ_API_KEY`, `MISTRAL_API_KEY`, `CURRENTSAPI_KEY`, `JWT_SECRET`, `REDIS_URL`, `BACKFILL_WINDOW_DAYS`, `EVENT_ARCHIVAL_DAYS`
3. `main.py` — app factory, lifespan (registers event subscribers on startup), CORS middleware, master router mount
4. `app/core/config.py` — `Settings` via `pydantic-settings`
5. `app/database/base.py` — `DeclarativeBase` + `TimestampMixin`
6. `app/database/session.py` — `AsyncSession` factory + `get_db()`
7. `app/core/logging.py` — structlog configuration

**Done when:**
- `uvicorn main:app --reload` starts without errors
- `GET /` returns `{"status": "ok"}`
- DB connection established and logged on startup
- `create extension if not exists vector;` runs cleanly against the target DB

---

### ✅ STEP 1 — Enums

**Goal:** All enumerations defined before any model uses them.

Tasks:
1. `app/models/enums.py`:
   `BrandStatusEnum` (active/paused/churned), `EventStatusEnum` (raw/verified/archived),
   `TrendStageEnum` (rising/peaking/fading), `SentimentEnum` (positive/negative/neutral/mixed),
   `OpportunityStatusEnum` (pending/viewed/dismissed/acted_on), `RiskLevelEnum` (low/medium/high),
   `BrandUserRoleEnum` (owner/member), `APIProviderEnum` (currentsapi/groq/mistral)

**Rules:**
- All enums inherit `(str, Enum)`
- `SCREAMING_SNAKE_CASE` for values

**Done when:** file imports cleanly, all values present and correctly named

---

### ✅ STEP 2 — ORM Models

**Goal:** All models defined, relationships wired, ready for Alembic — matches `architecture.md` sections 4 and 8.

**Implement in this order:**
1. `app/models/brand.py` — 5-axis profile + embeddings
2. `app/models/trend_signal.py`
3. `app/models/event.py` — 5-axis profile + embeddings, `status` includes `archived`
4. `app/models/opportunity.py` — per-axis similarity scores + composite/relevance/confidence
5. `app/models/risk_assessment.py`
6. `app/models/campaign_recommendation.py`
7. `app/models/platform_event.py`
8. `app/models/brand_user.py`
9. `app/models/api_usage_log.py`
10. `app/models/__init__.py` — import all models

**Rules:**
- Only `Mapped[]` + `mapped_column()` — never `Column()`
- Only `back_populates` — never `backref`
- Every FK has explicit `ondelete`
- `vector(1024)` columns use `pgvector.sqlalchemy.Vector(1024)`
- Every model has `__repr__`

**Done when:**
- All models import without circular import errors
- `alembic revision --autogenerate -m "initial schema"` generates SQL for all tables, including the `events (status, verified_at)` composite index
- Developer reviews the SQL and confirms it is correct

---

### ✅ STEP 3 — Pydantic Schemas

**Goal:** All request/response contracts defined.

**Implement in this order:**
1. `app/schemas/common.py` — `BaseSchema`, `PaginatedResponse[T]`, `MessageResponse`
2. `app/schemas/auth.py` — `LoginRequest`, `TokenOut`
3. `app/schemas/brand.py` — `BrandCreate` (5 axes as required text fields), `BrandOut`, `BrandUpdate`
4. `app/schemas/event.py` — `EventOut`
5. `app/schemas/opportunity.py` — `OpportunityOut`, `OpportunityListOut`
6. `app/schemas/risk_assessment.py` — `RiskAssessmentOut`
7. `app/schemas/campaign_recommendation.py` — `CampaignRecommendationOut`
8. `app/schemas/platform_event.py` — `FeedbackRequest`
9. `app/schemas/brand_user.py` — `BrandUserCreate`, `BrandUserOut`
10. `app/schemas/stats.py` — `Stats` (frozen)

**Rules:**
- All schemas use `model_config = ConfigDict(from_attributes=True)`
- Never expose raw embedding vectors in any `Out` schema

**Done when:**
- All schemas import cleanly
- `BrandCreate` rejects a request missing any of the 5 axis fields
- Embedding fields never appear in generated OpenAPI schema

---

### ✅ STEP 4 — Core Infrastructure

**Goal:** Auth, dependencies, exceptions, middleware.

Tasks:
1. `app/core/security.py` — `hash_password`, `verify_password`, `create_access_token`, `decode_token`
2. `app/core/exceptions.py` — `BrandNotFoundException`, `EventNotFoundException`, `OpportunityNotFoundException`, `UnauthorizedException`, `ForbiddenException`, `AIEngineException`, `LLMProviderExhaustedException`
3. `app/core/dependencies.py` — `get_db()`, `get_current_brand_user(token, db)`, `require_role(*roles)`
4. `app/core/middleware.py` — CORS configuration, request logging
5. `app/api/router.py` — empty master router, populated as features are built

**Done when:**
- `get_current_brand_user` raises 401 for invalid/expired token
- App starts cleanly with all infrastructure initialized

---

### ✅ STEP 5 — Event Bus Bootstrap

**Goal:** The backbone that wires every later feature together — build this before any pipeline logic exists.

Tasks:
1. `app/events/bus.py`
   - `EventBus` class — `publish(event_name: str, **payload)`, `subscribe(event_name: str, handler: Callable)`
   - `bus` singleton instance
2. `app/events/registry.py`
   - `register_all_subscribers()` — imports and wires every subscriber module (populated incrementally as features are built); called once from `main.py`'s lifespan on startup

**Event catalog (filled in as features are built, documented here so it's never scattered):**

| Event name | Published by | Subscribed by |
|---|---|---|
| `signal.ingested` | Feature 1 (ingestion) | Feature 2 (clustering) |
| `event.updated` | Feature 2 (clustering) | Feature 3 (enrichment) |
| `event.verified` | Feature 3 (enrichment) | Feature 5 (matchmaking) |
| `opportunity.created` | Feature 5 (matchmaking), Feature 9 (backfill) | Feature 6 (risk), Feature 7 (creative) |
| `brand.onboarded` | Feature 4 (brand onboarding) | Feature 9 (backfill) |

**Done when:**
- `bus.publish()` with no subscribers registered does not raise
- `bus.subscribe()` + `bus.publish()` round-trips correctly in a standalone test
- `register_all_subscribers()` runs once at startup, logged

---

### ✅ STEP 6 — AI Engine Bootstrap (Agno + Groq + Mistral)

**Goal:** The actual AI layer — real, not stubbed. Lives under `app/core/` (model/client factories, shared by every agent) and `app/services/agents/` (the 4 agents themselves).

Tasks:

1. `app/core/ai_models.py`
   - `get_reasoning_model()` → `agno.models.groq.Groq(id="llama-3.3-70b-versatile")`
   - `get_fallback_model()` → `agno.models.mistral.MistralChat(id="mistral-large-latest")`
   - `get_embedder()` → `agno.embedder.mistral.MistralEmbedder(id="mistral-embed")`

2. `app/core/ai_resilience.py`
   - `run_with_fallback(agent_factory, prompt, **kwargs) -> AgentResponse`
     - Builds the agent with the Groq model, runs it
     - On timeout/rate-limit/error: rebuilds with the Mistral model, retries once
     - Circuit-breaker: after N consecutive Groq failures in a window, skip straight to Mistral for a cooldown period
     - Logs every attempt (provider, tokens, success/failure, fallback reason) to `api_usage_log`
   - `embed_text(text: str) -> list[float]` — wraps `get_embedder()`, logs to `api_usage_log`

3. `app/services/agents/event_intelligence.py` — `EventIntelligenceAgent`, structured output: `{summary, sentiment, trend_stage, theme, ethical_alignment, target_audience, industry, brand_voice}`
4. `app/services/agents/matchmaking.py` — `MatchmakingAgent`, structured output: `{relevance_score, confidence_score, match_reasoning}`
5. `app/services/agents/risk_assessment.py` — `RiskAssessmentAgent`, structured output: `{risk_level, risk_factors, recommendation}`
6. `app/services/agents/creative_assistant.py` — `CreativeAssistantAgent`, structured output: `{concepts, content_ideas, ad_angles, cta}`

**Rules:**
- Every agent uses Agno's structured output mode (Pydantic response model) — no free-text parsing
- No agent call skips the resilience wrapper or usage logging

**Done when:**
- Each agent runs standalone against a hand-written test payload and returns valid structured output
- Killing the Groq API key (simulated) still returns a valid response via Mistral fallback
- `api_usage_log` has a row for every call made during the above tests

---

### ✅ STEP 7 — Ingestion Scheduler Bootstrap

**Goal:** Celery + Redis wired up for the two scheduled jobs: news polling and event archival.

Tasks:
1. `app/core/celery_app.py` — Celery app instance, Redis broker/backend config
2. `app/core/currents_client.py` — thin httpx wrapper around CurrentsAPI (`latest-news`, `search`), retry/backoff on 429
3. `app/core/beat_schedule.py` — two schedule entries: `poll_currentsapi` (every 3h, body in Feature 1) and `archive_stale_events` (daily, body in Feature 9)

**Done when:**
- `celery -A app.core.celery_app worker` and `celery -A app.core.celery_app beat` both start without errors
- A manual test task round-trips through Redis successfully

---

## FEATURES

---

### ✅ FEATURE 1 — CurrentsAPI Ingestion Job

**Files touched:** `app/services/ingestion_service.py`, `app/repositories/trend_signal_repo.py`, `app/core/beat_schedule.py`, `tests/integration/test_ingestion.py`

**Repo:**
- `create_if_not_exists(db, source, external_id, title, url, published_at, raw_payload) -> TrendSignal | None`

**Service (`ingestion_service.py`):**
- `poll_currentsapi()` — Celery task body, runs every 3h
  - Calls `currents_client.latest_news()` across configured categories
  - Persists each article via `create_if_not_exists`
  - For every newly created signal, publishes `"signal.ingested"` (payload: `signal_id`)
  - Logs call to `api_usage_log` with `provider='currentsapi'`

**Tests:**
- First poll creates N `trend_signals` rows and publishes N `signal.ingested` events
- Re-polling the same articles creates zero duplicate rows and publishes zero events
- CurrentsAPI 429 → task retries with backoff, does not crash

**Done when:** all 3 tests pass

---

### ✅ FEATURE 2 — Trend Signal Clustering & Dedup

**Files touched:** `app/services/clustering_service.py`, `app/repositories/event_repo.py`, `app/events/ingestion_events.py`, `tests/unit/test_clustering.py`

**Repo (`event_repo.py`):**
- `create(db, data: dict) -> Event`
- `find_similar(db, embedding, threshold) -> Event | None`

**Service (`clustering_service.py`):**
- `cluster_signal(db, signal_id: UUID) -> Event`
  - Embeds the signal title via `embed_text()`
  - Finds an existing non-archived `Event` within threshold, or creates a new raw shell
  - Attaches the signal, increments `source_count` if merged
  - Publishes `"event.updated"` (payload: `event_id`)

**Event wiring (`events/ingestion_events.py`):**
- Subscribe to `"signal.ingested"` → call `clustering_service.cluster_signal()`
- Registered in `events/registry.py`

**Tests:**
- Two near-duplicate titles cluster into one event, `event.updated` published once per signal
- Unrelated article creates a new event
- Threshold configurable via settings

**Done when:** all 3 tests pass

---

### ✅ FEATURE 3 — Event Intelligence Agent (full extraction)

**Files touched:** `app/services/event_intelligence_service.py`, `app/repositories/event_repo.py` (extend), `app/events/clustering_events.py`, `tests/integration/test_event_intelligence.py`

**Service (`event_intelligence_service.py`):**
- `verify_and_enrich(db, event_id: UUID) -> Event`
  - Skips if already `verified` (idempotent — `event.updated` can fire multiple times per event as signals attach)
  - Runs `EventIntelligenceAgent` via `run_with_fallback()` over all attached signals
  - Populates `summary`, `sentiment`, `trend_stage`, all 5 axes, embeds each axis individually
  - Sets `status='verified'`, `verified_at=now()`
  - Publishes `"event.verified"` (payload: `event_id`)

**Event wiring (`events/clustering_events.py`):**
- Subscribe to `"event.updated"` → call `verify_and_enrich()`

**Tests:**
- A cluster of 3 signals produces one verified event, all 5 axes + embeddings populated, `event.verified` published once
- Re-firing `event.updated` on an already-verified event is a no-op (no duplicate LLM call)
- Agent output missing a required field → `AIEngineException`, event stays `raw`
- Groq failure simulated → Mistral fallback still produces a valid verified event

**Done when:** all 4 tests pass

---

### ✅ FEATURE 4 — Brand Onboarding & Embedding

**Files touched:** `app/repositories/brand_repo.py`, `app/services/brand_service.py`, `app/api/v1/brands.py`, `tests/integration/test_brand_onboarding.py`

**Repo:** `create`, `update`, `get`, `get_all_active`

**Service (`brand_service.py`):**
- `onboard_brand(db, data: BrandCreate) -> Brand`
  - Persists 5 axes, embeds each individually via `embed_text()`
  - Publishes `"brand.onboarded"` (payload: `brand_id`)
- `update_brand(db, brand_id, data: BrandUpdate) -> Brand` — re-embeds only changed axes

**Route (`api/v1/brands.py`):**
- `POST /brands` → `201 BrandOut`
- `PATCH /brands/{brand_id}` → `200 BrandOut`

**Tests:**
- Onboarding → 201, all 5 embeddings populated, `brand.onboarded` published
- Missing axis → 422
- Updating one axis only re-embeds that one

**Done when:** all 3 tests pass

---

### ✅ FEATURE 5 — Matchmaking Engine (event → brands)

**Files touched:** `app/services/matchmaking_service.py`, `app/repositories/opportunity_repo.py`, `app/events/enrichment_events.py`, `tests/integration/test_matchmaking.py`

**Repo:** `create(db, data: dict) -> Opportunity`, `exists(db, event_id, brand_id) -> bool`

**Service (`matchmaking_service.py`):**
- `match_event_to_brands(db, event_id: UUID) -> list[Opportunity]`
  - For every active brand: 5-axis cosine similarity → `composite_score` (weighted average, default 0.2 each)
  - Skip if below threshold (default 0.5) or already exists
  - Surviving candidates → `MatchmakingAgent` via `run_with_fallback()` → `relevance_score`, `confidence_score`, `match_reasoning`
  - Create `Opportunity`, publish `"opportunity.created"` (payload: `opportunity_id`) per row

**Event wiring (`events/enrichment_events.py`):**
- Subscribe to `"event.verified"` → call `match_event_to_brands()`

**Tests:**
- Aligned event/brand → opportunity created, `opportunity.created` published
- Unrelated → below threshold, no opportunity, no LLM call wasted
- Duplicate run → no duplicate opportunity
- `match_reasoning` references all 5 axes

**Done when:** all 4 tests pass

---

### ✅ FEATURE 6 — Risk Assessment Agent

**Files touched:** `app/services/risk_service.py`, `app/repositories/risk_assessment_repo.py`, `app/events/matchmaking_events.py`, `tests/integration/test_risk_assessment.py`

**Repo:** `create(db, opportunity_id, data: dict) -> RiskAssessment`

**Service (`risk_service.py`):**
- `assess(db, opportunity_id: UUID) -> RiskAssessment` — runs `RiskAssessmentAgent` via `run_with_fallback()`, always creates a row (flag, never silently drop)

**Event wiring (`events/matchmaking_events.py`):**
- Subscribe to `"opportunity.created"` → call `assess()`

**Tests:**
- Politically sensitive event → `risk_level='high'`, non-empty `risk_factors`
- Neutral event → `risk_level='low'`
- Exactly one assessment per opportunity

**Done when:** all 3 tests pass

---

### ✅ FEATURE 7 — Creative Assistant Agent

**Files touched:** `app/services/creative_service.py`, `app/repositories/campaign_recommendation_repo.py`, `app/events/matchmaking_events.py` (extend), `tests/integration/test_creative_assistant.py`

**Service (`creative_service.py`):**
- `generate(db, opportunity_id: UUID) -> CampaignRecommendation` — runs `CreativeAssistantAgent` via `run_with_fallback()`

**Event wiring:**
- Same `"opportunity.created"` event, second independent subscriber in `events/matchmaking_events.py` — risk and creative run in parallel, neither blocks the other

**Tests:**
- Output contains at least one item in each of concepts/content_ideas/ad_angles
- Reflects the brand's `brand_voice` (spot-check tone, not exact match)

**Done when:** both tests pass

---

### ✅ FEATURE 8 — Opportunities API, Platform Auth & Feedback

**Files touched:** `app/repositories/opportunity_repo.py` (extend), `app/repositories/brand_user_repo.py`, `app/repositories/platform_event_repo.py`, `app/services/opportunity_service.py`, `app/services/auth_service.py`, `app/services/feedback_service.py`, `app/api/v1/opportunities.py`, `app/api/v1/auth.py`, `tests/integration/test_opportunities_api.py`, `tests/integration/test_auth.py`, `tests/integration/test_feedback.py`

**Repo (extend `opportunity_repo.py`):** `get_for_brand(db, brand_id, status_filter, skip, limit)`, `count_for_brand(...)`
**Repo (`brand_user_repo.py`):** `create`, `get_by_email`
**Repo (`platform_event_repo.py`):** `create_or_update(db, opportunity_id, brand_id, seen_at, feedback)`

**Services:**
- `opportunity_service.list_opportunities(...)`, `get_opportunity_detail(...)` (joins risk + campaign data)
- `auth_service.register_brand_owner(...)`, `login(...)`
- `feedback_service.mark_seen(...)`, `submit_feedback(...)`

**Routes:**
- `POST /auth/login` → `200 TokenOut`
- `GET /opportunities` → `200 PaginatedResponse[OpportunityOut]` (scoped to authenticated brand)
- `GET /opportunities/{id}` → `200 OpportunityOut`
- `POST /opportunities/{id}/seen` → `200 MessageResponse`
- `POST /opportunities/{id}/feedback` → `200 MessageResponse`

**Tests:**
- Valid login → 200 usable JWT; wrong password → 401
- Brand only sees its own opportunities; requesting another brand's by id → 403
- Filtering by status returns correct subset
- Feedback submitted twice updates, doesn't duplicate

**Done when:** all tests across the three test files pass

---

### ✅ FEATURE 9 — New-Brand Backfill & Event Archival

**Files touched:** `app/services/matchmaking_service.py` (extend), `app/services/event_retention_service.py`, `app/events/brand_events.py`, `app/core/beat_schedule.py` (extend), `tests/integration/test_backfill.py`, `tests/unit/test_retention.py`

**Service (extend `matchmaking_service.py`):**
- `match_brand_to_recent_events(db, brand_id: UUID, window_days: int = settings.BACKFILL_WINDOW_DAYS) -> list[Opportunity]`
  - Pulls events where `status='verified'` and `verified_at >= now() - window_days`
  - Same 5-axis cosine + composite score + threshold + `MatchmakingAgent` logic as `match_event_to_brands`
  - Publishes `"opportunity.created"` per row — reuses Feature 6/7's existing subscribers, no special-cased risk/creative path

**Event wiring (`events/brand_events.py`):**
- Subscribe to `"brand.onboarded"` → call `match_brand_to_recent_events()`

**Service (`event_retention_service.py`):**
- `archive_stale_events()` — Celery task body, runs daily
  - Sets `status='archived'` for events where `verified_at < now() - settings.EVENT_ARCHIVAL_DAYS`
  - Archived events excluded from both normal matchmaking and backfill queries

**Tests (`test_backfill.py`):**
- New brand onboarded with 5 events already verified in the last 7 days, one clearly aligned → gets exactly one backfilled opportunity with full risk + creative data attached
- Events older than `BACKFILL_WINDOW_DAYS` are not considered
- Archived events are never backfilled even if otherwise aligned

**Tests (`test_retention.py`):**
- Events older than `EVENT_ARCHIVAL_DAYS` get archived by the sweep
- Recently verified events are untouched
- Archived events excluded from `match_event_to_brands`'s active pool going forward

**Done when:** all 6 tests (3+3) pass

---

### ✅ FEATURE 10 — Admin Stats & Cost Monitoring

**Files touched:** `app/services/stats_service.py`, `app/api/v1/admin.py`, `tests/unit/test_stats_service.py`

**Service:**
- `compute_platform_stats(db) -> Stats` — total events, opportunities, active brands
- `compute_cost_report(db, window) -> dict` — sums `api_usage_log` by provider
- `compute_fallback_rate(db, window) -> float` — % of LLM calls that hit Mistral fallback

**Routes:**
- `GET /admin/stats` → `200 Stats`
- `GET /admin/cost-report` → `200 dict`

**Tests:**
- Stats with no data → zeros, no division errors
- Cost report sums correctly across providers
- Fallback rate correct against seeded data

**Done when:** all 3 tests pass

---

### ✅ FEATURE 11 — Full Lifecycle Integration Tests

**Goal:** End-to-end smoke test of the entire event-driven pipeline working together, including backfill.

**Files touched:** `tests/integration/test_full_lifecycle.py`

**Tests:**

1. **Happy path (new event, existing brands):**
   - Publish `signal.ingested` (mocked article) → clustering → enrichment → matchmaking → risk + creative all complete via the event bus alone, no direct service calls in the test
   - Brand logs in, fetches `/opportunities`, sees the correct entry with risk + creative data attached
   - Brand submits feedback

2. **Backfill path (new brand, existing events):**
   - Seed 3 verified events (1 aligned, 2 not) before onboarding
   - Onboard a new brand → `brand.onboarded` fires → exactly 1 backfilled opportunity appears, fully processed (risk + creative attached), without waiting for a new news cycle

3. **Resilience path:**
   - Groq forced to fail mid-pipeline → Mistral fallback completes every step without a 500

4. **Multi-tenancy boundary:**
   - Brand A never sees Brand B's opportunities via any endpoint

5. **Retention path:**
   - An event older than `EVENT_ARCHIVAL_DAYS` gets archived by the sweep and is excluded from a subsequent backfill for a newly onboarded brand

**Done when:** all 5 scenarios pass, `pytest` green, service coverage > 80%

---

## COMPLETION CHECKLIST

- [ ] All tables created by Alembic, including vector columns and the `events (status, verified_at)` index
- [ ] JWT login → protected route works, scoped correctly per brand
- [ ] CurrentsAPI ingestion runs on schedule, dedups correctly, publishes `signal.ingested`
- [ ] Full event chain (`signal.ingested` → ... → `opportunity.created`) runs with zero direct cross-service calls — verified by grep, not just tests
- [ ] Event Intelligence Agent populates all 5 axes + embeddings for every verified event
- [ ] Brand onboarding populates all 5 axes + embeddings, publishes `brand.onboarded`
- [ ] Matchmaking produces correct composite scores, only creates opportunities above threshold
- [ ] Every opportunity has exactly one risk assessment and one campaign recommendation, produced independently
- [ ] New-brand backfill delivers a populated feed immediately on onboarding, scoped to `BACKFILL_WINDOW_DAYS`
- [ ] Daily archival sweep correctly ages out old events and they're excluded from backfill/matchmaking going forward
- [ ] Groq → Mistral fallback works for every agent, logged correctly, circuit-breaker tested
- [ ] Platform API scopes all data correctly per authenticated brand
- [ ] Feedback loop (seen/up/down) recorded and queryable
- [ ] Cost report and fallback-rate stats accurate against `api_usage_log`
- [ ] All routes grouped by tag in Swagger UI
- [ ] `pytest` green, >80% service coverage
- [ ] No hardcoded API keys or secrets
- [ ] No email delivery code present (platform-only, per scope)
- [ ] No X/Reddit ingestion code present (deferred, per scope)
