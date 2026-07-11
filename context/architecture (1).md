# TrendSync AI — Architecture Document (v2)

## 1. Scope of this version

Locked decisions (updated):

| Decision | Choice |
|---|---|
| News source | CurrentsAPI (latest/breaking endpoint, free tier: ~600-1,000 req/day, commercial use permitted) |
| Trend detection method | No spike-detector — pull general breaking/latest news, let the AI judge relevance and stage |
| X (Twitter) integration | Deferred to future phase |
| Reddit (r/algeria) integration | Deferred to future phase |
| Hosting | Cloud (AWS or GCP) |
| AI agent framework | **Agno** (model-agnostic Python agent framework) |
| Embedding model | **Mistral** (embeddings API) |
| Reasoning LLM | **Groq** (primary, fast inference) → **Mistral** (fallback if Groq call fails) |
| Delivery channel | **Client-facing platform (dashboard)** — email deferred to a later phase |
| Client base | Dozens+ brands (multi-tenant by design) |

Assumptions still in play (flag if wrong): Postgres + pgvector as the single datastore, FastAPI backend, Celery/Redis for scheduled ingestion, Next.js for the platform frontend.

---

## 2. The matching model — parallel attribute axes

Events and brands are described along **five parallel axes**. Each axis on the event side is matched against its counterpart axis on the brand side — not a single flat embedding comparison, but five independent cosine comparisons that get combined into a composite score. This is more precise than one blended embedding because it lets the system explain *which* dimension drove a match (useful for the `match_reasoning` field brands actually see).

| Event axis | Brand axis | What it captures |
|---|---|---|
| `theme` | `brand_identity` | What the event is fundamentally about, vs. who the brand fundamentally is |
| `ethical_alignment` | `brand_values` | The event's ethical/social charge, vs. the brand's stated values |
| `target_audience` | `target_audience` | Who the event's narrative reaches, vs. who the brand sells to |
| `industry` | `industry` | Which industries the event touches, vs. the brand's own industry |
| `brand_voice` | `brand_voice` | The tone the event carries (urgent, celebratory, serious...), vs. the brand's communication tone |

Each axis is stored as free text **and** its own embedding vector (Mistral). Matching = five cosine similarities → weighted composite score → threshold filter → only above-threshold pairs get sent to the reasoning agent (Groq/Mistral) for a final relevance/confidence score and a human-readable explanation.

```
similarity_theme            = cosine(event.theme_embedding, brand.brand_identity_embedding)
similarity_ethical           = cosine(event.ethical_alignment_embedding, brand.brand_values_embedding)
similarity_audience           = cosine(event.target_audience_embedding, brand.target_audience_embedding)
similarity_industry            = cosine(event.industry_embedding, brand.industry_embedding)
similarity_voice                = cosine(event.brand_voice_embedding, brand.brand_voice_embedding)

composite_score = weighted_average(all five, default weights 0.2 each — tune per learnings)
```

Composite score above threshold → candidate opportunity → Groq reasoning agent scores + explains → `Opportunity` row created.

---

## 3. Pipeline overview

```
CurrentsAPI (breaking/latest news, polled every ~3h)
        |
        v
Ingestion Worker  -->  raw articles stored as TrendSignal rows
        |
        v
Event Intelligence Agent (Agno, Groq -> Mistral fallback)
  - dedupe/cluster near-duplicate articles (Mistral embedding similarity)
  - extract: theme, ethical_alignment, target_audience, industry, brand_voice
  - embed each axis (Mistral)
        |
        v
Event Knowledge Base (Postgres + pgvector)
        |
        v                                   Brand Knowledge Base
Matchmaking Engine  <----------------------  (5-axis profile + embeddings,
  - 5-axis cosine similarity                  onboarded via the platform)
  - Agno reasoning agent: composite score, confidence, explanation
        |
        v
Opportunity created (event x brand pair)
        |
        v
Risk Assessment Agent (Agno, Groq -> Mistral fallback)
        |
        v
Creative Assistant Agent (Agno, Groq -> Mistral fallback)
        |
        v
Platform (client dashboard — opportunities feed, filters, feedback)
```

---

## 4. Database schema (PostgreSQL 16 + pgvector)

```sql
create extension if not exists vector;

-- Brand Knowledge Base — 5-axis profile
create table brands (
    id                        uuid primary key default gen_random_uuid(),
    name                      text not null,
    brand_identity            text not null,
    brand_identity_embedding  vector(1024),
    brand_values              text not null,
    brand_values_embedding    vector(1024),
    target_audience           text not null,
    target_audience_embedding vector(1024),
    industry                  text not null,
    industry_embedding        vector(1024),
    brand_voice               text not null,
    brand_voice_embedding     vector(1024),
    status                    text not null default 'active', -- active | paused | churned
    created_at                timestamptz not null default now(),
    updated_at                timestamptz not null default now()
);

-- Raw ingestion, one row per article pulled from CurrentsAPI
create table trend_signals (
    id              uuid primary key default gen_random_uuid(),
    source          text not null default 'currentsapi',
    external_id     text not null,
    title           text not null,
    url             text not null,
    published_at    timestamptz,
    raw_payload     jsonb not null,
    event_id        uuid references events(id),
    ingested_at     timestamptz not null default now(),
    unique (source, external_id)
);

-- Structured, brand-agnostic event record — 5-axis profile
create table events (
    id                            uuid primary key default gen_random_uuid(),
    title                         text not null,
    summary                       text not null,
    sentiment                     text,             -- positive | negative | neutral | mixed
    trend_stage                   text,              -- rising | peaking | fading
    theme                         text not null,
    theme_embedding               vector(1024),
    ethical_alignment             text not null,
    ethical_alignment_embedding   vector(1024),
    target_audience               text not null,
    target_audience_embedding     vector(1024),
    industry                      text not null,
    industry_embedding            vector(1024),
    brand_voice                   text not null,
    brand_voice_embedding         vector(1024),
    status                        text not null default 'raw', -- raw | verified | archived
    source_count                  int not null default 1,
    detected_at                   timestamptz not null default now(),
    verified_at                   timestamptz
);

-- Event x Brand pairing
create table opportunities (
    id                uuid primary key default gen_random_uuid(),
    event_id          uuid not null references events(id),
    brand_id          uuid not null references brands(id),
    similarity_theme    float not null,
    similarity_ethical   float not null,
    similarity_audience  float not null,
    similarity_industry  float not null,
    similarity_voice     float not null,
    composite_score      float not null,
    relevance_score      float not null,   -- from the reasoning agent, not raw cosine
    confidence_score     float not null,
    match_reasoning       jsonb not null,   -- per-axis explanation text
    status                text not null default 'pending', -- pending | viewed | dismissed | acted_on
    created_at            timestamptz not null default now(),
    unique (event_id, brand_id)
);

create table risk_assessments (
    id                uuid primary key default gen_random_uuid(),
    opportunity_id    uuid not null unique references opportunities(id),
    risk_level        text not null,     -- low | medium | high
    risk_factors      text[],
    recommendation    text not null,
    created_at        timestamptz not null default now()
);

create table campaign_recommendations (
    id                uuid primary key default gen_random_uuid(),
    opportunity_id    uuid not null unique references opportunities(id),
    concepts          text[],
    content_ideas     text[],
    ad_angles         text[],
    cta               text,
    created_at        timestamptz not null default now()
);

-- Platform-native delivery — no email in v1
create table platform_events (
    id                uuid primary key default gen_random_uuid(),
    opportunity_id    uuid not null references opportunities(id),
    brand_id          uuid not null references brands(id),
    seen_at           timestamptz,
    feedback          text,   -- null | 'up' | 'down' — feeds future matching tuning
    created_at        timestamptz not null default now()
);

create table brand_users (
    id            uuid primary key default gen_random_uuid(),
    brand_id      uuid not null references brands(id),
    email         text not null unique,
    password_hash text not null,
    role          text not null default 'member', -- owner | member
    created_at    timestamptz not null default now()
);

create table api_usage_log (
    id              uuid primary key default gen_random_uuid(),
    provider        text not null,     -- currentsapi | groq | mistral
    endpoint        text,
    calls           int not null default 1,
    tokens_in       int,
    tokens_out      int,
    cost_estimate   numeric(10,4),
    window_start    timestamptz not null default now()
);

create index on brands using ivfflat (brand_identity_embedding vector_cosine_ops) with (lists = 100);
create index on events using ivfflat (theme_embedding vector_cosine_ops) with (lists = 100);
create index on opportunities (brand_id, status);
create index on trend_signals (event_id);
```

---

## 5. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend API | Python 3.12 + FastAPI | Async-friendly, integrates cleanly with Agno |
| AI agent framework | **Agno** | Model-agnostic — lets Groq/Mistral swap happen at config level, not code level; built-in knowledge/memory/reasoning primitives fit this pipeline directly |
| Reasoning LLM | **Groq** (`agno.models.groq.Groq`) primary, **Mistral** (`agno.models.mistral.MistralChat`) fallback on failure/timeout | Groq's inference speed suits the batch-processing cadence; Mistral fallback avoids a hard outage if Groq rate-limits or errors |
| Embeddings | **Mistral** (`agno.embedder.mistral.MistralEmbedder`) | One embedding provider, used consistently across all five axes for both events and brands so cosine comparisons stay meaningful |
| Scheduled ingestion | Celery + Redis (beat scheduler) | Poll CurrentsAPI every ~3h |
| Database | PostgreSQL 16 + pgvector | One datastore for relational + vector data at this scale |
| Managed DB hosting | AWS RDS or Supabase | Either works |
| News ingestion source | CurrentsAPI | Locked in |
| Platform frontend | Next.js | Client dashboard — opportunities feed, brand profile management, feedback (thumbs up/down) |
| Platform auth | JWT via `brand_users` | Simple, no third-party auth vendor needed at this stage |
| Monitoring | Sentry (errors) + cron cost report off `api_usage_log` | Tracks Groq/Mistral/CurrentsAPI spend |
| Deployment | Containers on AWS ECS Fargate or GCP Cloud Run | No server management, scales with client count |

---

## 6. Resilience note — Groq → Mistral fallback

Every reasoning call (event verification, matchmaking explanation, risk assessment, creative generation) goes through a thin resilience wrapper: try Groq first; on timeout, rate-limit, or error response, retry the same prompt against Mistral. Both calls get logged to `api_usage_log` with `provider` set accordingly, so you can see in the cost report how often the fallback actually fires — a high fallback rate is itself a signal worth watching (Groq capacity or rate-limit tuning needed).

---

## 7. Deferred (future phases)

- Email delivery channel (platform-only for v1)
- X (Twitter) trend ingestion
- Reddit (r/algeria) ingestion
- AI-generated campaign visuals/mockups
- Weather, government, sports API integrations
- Predictive/anticipatory trend modeling
- Self-tuning axis weights (using `platform_events.feedback` as a training signal)

---

## 8. Data retention & new-brand backfill

**Problem this section fixes:** as originally designed, matchmaking only fires when a *new* `Event` is created — a brand onboarded today would see an empty feed until the next news cycle produced something, and nothing ever re-checks the backlog of already-verified events sitting in the DB.

### Backfill on onboarding

`brand_service.onboard_brand()` fires a `"brand.onboarded"` event after the brand + its 5 embeddings are persisted. A subscriber runs the **reverse** of normal matchmaking — instead of "one event vs. all brands," it's "one new brand vs. recent events":

```
match_brand_to_recent_events(db, brand, window_days=7)
  -> pulls events where status='verified' and verified_at >= now() - window_days
  -> same 5-axis cosine + composite score + threshold logic as normal matchmaking
  -> creates Opportunity rows for any that clear the threshold
  -> fires "opportunity.created" for each — reuses the same risk/creative subscribers
     as the normal pipeline, so a backfilled opportunity gets full treatment,
     not a stripped-down version
```

`backfill_window_days` (default: 7) is a setting, not a hardcoded constant — events older than that are treated as stale for a first impression, even though they still exist in the DB.

### Retention / archival

Nothing is ever hard-deleted in v1 — `trend_signals`, `events`, and `opportunities` all persist indefinitely; there's no destructive cleanup job. What does happen:

- A daily scheduled job (`archive_stale_events`, Celery Beat) sets `events.status = 'archived'` for any event where `verified_at < now() - 30 days` (setting: `event_archival_days`).
- Archived events are excluded from the backfill query (`status='verified'` only) and from normal matchmaking's "active event" pool, but remain queryable for historical/reporting purposes.
- This keeps the backfill query bounded as the platform accumulates months of history, instead of scanning an ever-growing table.

### Index addition

```sql
create index on events (status, verified_at);
```
Supports both the daily archival sweep and the onboarding backfill query efficiently.
