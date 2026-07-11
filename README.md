KNOWN AI
A modernized, AI-powered marketing calendar for the age of real-time trends.

[Hackathon Name] Submission — [Team Name]

================================================================
TABLE OF CONTENTS
================================================================
- Overview
- The Problem
- The Solution
- How It Works
- Why Algeria First
- Architecture
- The Matching Algorithm
- Tech Stack
- Project Structure
- API Overview
- Documentation
- Roadmap
- Status

================================================================
OVERVIEW
================================================================
Every marketing team already works from a calendar: Ramadan, Eid, Black
Friday, the Algiers International Fair in June. These fixed, predictable
events are useful, but they only capture what marketers already know is
coming. They say nothing about everything that happens in between.

TrendSync AI takes that same calendar marketers already trust and gives
it a pulse. Instead of a static yearly list, it's a continuously updated,
AI-matched feed of real-world opportunities, personalized to each brand,
verified against real sources, and paired with concrete creative
guidance.

We're not inventing the marketing calendar. We're modernizing one that
already works.

================================================================
THE PROBLEM
================================================================
Traditional marketing calendars are static and manually maintained. They
work well for recurring, predictable events, but they miss everything
emergent:

- A heatwave hits France — sellers of air conditioners or cooling
  screens have no automatic way to know this is a moment to act.
- A TV series makes a specific style of jewelry suddenly desirable — the
  brands who could capitalize on it may never find out in time.
- A meme or cultural moment sweeps social media — personalized product
  sellers (like custom t-shirt makers) miss the window entirely.

The result: marketers react late, or not at all, to opportunities a
fixed yearly calendar was never built to capture.

================================================================
THE SOLUTION
================================================================
KNOWN AI continuously monitors real-world signals, verifies what's
actually happening (not just that something is trending, but why), and
matches each event against every client brand's profile — surfacing
only what's genuinely relevant, with a risk assessment and creative
suggestions attached.

Example: when Levi's trends on X in Algeria, a raw social spike alone
doesn't tell you why — it could be sarcasm, a biased pile-on, anything.
Cross-referencing against real news reveals the actual story (e.g. FIFA
playfully hid the Levi's logo at the World Cup). That verified context
is what lets the platform suggest a concrete, grounded action instead
of a generic "something is trending" alert.

================================================================
HOW IT WORKS
================================================================
1. Data Sources — News ingestion via CurrentsAPI (X/Twitter and Reddit
   r/algeria planned for later phases, once the core matching engine is
   validated).

2. Event Intelligence — Near-duplicate articles are clustered into a
   single event; an LLM agent extracts structure: theme, ethical
   alignment, target audience, industry, brand voice, sentiment, and
   trend stage.

3. Brand Knowledge Base — Each client provides a profile along the same
   five axes: brand identity, brand values, target audience, industry,
   brand voice.

4. Matchmaking — Five independent cosine similarities (one per axis
   pair) combine into a composite score. Only pairs that clear a
   threshold get a final LLM-scored relevance/confidence rating and a
   human-readable explanation.

5. Risk Assessment — Every opportunity is checked for controversy or
   reputational risk. Risky topics are never hidden — they're shown
   with clear guidance, because the goal is to act as a strategic
   partner, not a gatekeeper.

6. Creative Assistant — Campaign concepts, content ideas, ad angles,
   and CTAs, grounded in the real precedent behind the event.

7. Delivery — Through a client-facing platform (dashboard), chosen over
   email specifically because the roadmap includes AI-generated visual
   creative, which needs an interactive surface.



================================================================
ARCHITECTURE
================================================================
Event-driven pipeline — no stage calls the next stage directly; every
stage communicates exclusively through an in-process event bus, so one
stage failing never blocks the others:

  CurrentsAPI (polled ~3h)
        |
        v
  Ingestion  --> signal.ingested
        |
        v
  Clustering (dedup via embeddings)  --> event.updated
        |
        v
  Event Intelligence Agent (5-axis extraction)  --> event.verified
        |
        v
  Matchmaking Engine (5-axis cosine + LLM scoring)  --> opportunity.created
        |
        +--> Risk Assessment Agent
        +--> Creative Assistant Agent
                |
                v
          Platform (dashboard)

New brands trigger the same matchmaking logic in reverse against recent
events (brand.onboarded), so they get a populated feed immediately
instead of an empty one.

================================================================
THE MATCHING ALGORITHM
================================================================
Events and brands are each described along five parallel axes, embedded
independently:

  Event axis            Brand axis
  ---------------------  ---------------------
  theme                  brand_identity
  ethical_alignment      brand_values
  target_audience        target_audience
  industry               industry
  brand_voice            brand_voice

  composite_score = weighted_average(
      cosine(event.theme, brand.brand_identity),
      cosine(event.ethical_alignment, brand.brand_values),
      cosine(event.target_audience, brand.target_audience),
      cosine(event.industry, brand.industry),
      cosine(event.brand_voice, brand.brand_voice),
  )

Only pairs above a threshold get passed to an LLM agent for final
scoring — this two-stage design (cheap vector filter, then a selective
LLM call) keeps reasoning cost bounded as brand count grows.

================================================================
TECH STACK
================================================================
Layer            Choice                    Why
----------------  ------------------------  ---------------------------------
Backend           Python 3.12, FastAPI      Async-friendly, integrates
                                             cleanly with Agno
AI framework       Agno                      Model-agnostic — swap providers
                                             at config level
Reasoning LLM      Groq (primary) ->         Fast inference, automatic
                    Mistral (fallback)       failover on outage/rate-limit
Embeddings         Mistral                   Consistent provider across all
                                             five axes
Database           PostgreSQL 16 + pgvector  One datastore for relational +
                                             vector data at this scale
Scheduled jobs     Celery + Redis            News polling (~3h) and daily
                                             event archival
News source        CurrentsAPI               Free tier, commercial use
                                             permitted
Frontend           Next.js                   Client dashboard
Auth               JWT                       Brand-scoped access

================================================================
PROJECT STRUCTURE
================================================================
app/
  api/            routes only, no business logic
  core/           config, security, resilience wrapper, external clients
  database/       base, session
  models/         SQLAlchemy models + enums
  schemas/        Pydantic contracts
  repositories/   pure data access
  services/       business logic + services/agents/ (the 4 AI agents)
  events/         EventBus + subscribers — wires every stage together
  tests/

================================================================
API OVERVIEW
================================================================
Endpoint                          Method   Purpose
---------------------------------  -------  --------------------------------
/auth/login                        POST     Brand login -> JWT
/brands                            POST     Onboard a brand (5-axis profile)
/opportunities                     GET      Paginated, filterable feed for
                                             the authenticated brand
/opportunities/{id}                GET      Full detail incl. risk + creative
/opportunities/{id}/feedback       POST     Thumbs up/down — feeds future
                                             match tuning
/admin/cost-report                 GET      LLM/API spend by provider

================================================================
DOCUMENTATION
================================================================
- architecture.md       full system architecture and data flow
- db_schema.md          complete database schema and rationale
- ai_architecture.md    AI engine design, agents, resilience
- system_design.md      capacity estimation, scalability, reliability,
                         tradeoffs
- low_level_design.md   module breakdown, sequence diagrams, pseudocode
- SOP.md                step-by-step implementation plan

================================================================
ROADMAP
================================================================
Phase 1 (current) — CurrentsAPI ingestion, full AI pipeline, platform
dashboard

Phase 2 — Self-serve brand onboarding, X/Twitter and Reddit (r/algeria)
ingestion, feedback-driven match tuning

Phase 3 — AI-generated visual creative mockups, weather/government/
sports data sources, predictive trend forecasting, expansion into
cultural/awareness trends beyond commercial ones

================================================================
STATUS
================================================================
Hackathon MVP, targeting the Algerian market first. Email delivery,
X/Reddit ingestion, and visual creative generation are explicitly
deferred to keep the core matching engine the focus of this submission.
