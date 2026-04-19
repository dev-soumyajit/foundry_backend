"""
database/knowledge_seed.py
────────────────────────────
Seed data for the ChromaDB knowledge collection (Updated Q2 2026).

Contains the latest startup frameworks, efficiency-first market benchmarks,
and April 2026 industry data to ground LLM analyses in current reality.
"""

KNOWLEDGE_DOCUMENTS = [
    # ── Startup & Market Frameworks (2026 Efficiency Standards) ─────────────────
    {
        "id": "framework_tam_sam_som_2026",
        "content": """TAM SAM SOM Framework for Market Sizing:
TAM (Total Addressable Market): Total revenue opportunity. In 2026, VCs look for TAM > $5B for venture-scale potential due to market saturation.
SAM (Serviceable Addressable Market): The portion your tech stack/geography can reach. Target 20-40% of TAM.
SOM (Serviceable Obtainable Market): Your 3-year capture target. Seed-stage SOM should realistically be 2-5% of SAM.
Red flags: TAM < $2B (unless high-margin niche), or SOM > 20% in Year 1 (signals lack of competitive awareness).""",
        "metadata": {"category": "framework", "topic": "market_sizing", "year": 2026},
    },
    {
        "id": "framework_burn_multiple",
        "content": """The Burn Multiple (The 2026 Efficiency Holy Grail):
Formula: Net Burn / Net New ARR.
Benchmarks:
- Amazing: < 1.0 (You spend $1 to get $1+ of new ARR).
- Good: 1.0 - 1.5.
- Acceptable: 1.5 - 2.0.
- Red Flag: > 2.0 (Indicates inefficient growth or poor product-market fit).
Why it matters: In 2026, 'Default Alive' status is prioritized over 'Growth at all Costs'.""",
        "metadata": {"category": "framework", "topic": "efficiency_metrics", "year": 2026},
    },
    {
        "id": "framework_porter_five_forces",
        "content": """Porter's Five Forces for 2026 Competitive Analysis:
1. Threat of New Entrants: Focus on 'Agentic Moats' — can an AI agent replicate your core workflow?
2. Power of Suppliers: Dominated by GPU/Cloud providers (NVIDIA/Azure/AWS). Mitigate via multi-model architecture.
3. Power of Buyers: High due to SaaS fatigue. Lock-in requires deep workflow integration, not just UI.
4. Threat of Substitutes: The primary substitute in 2026 is 'In-house LLM agents' or open-source local models.
5. Competitive Rivalry: Intense in horizontal AI; lower in 'Vertical AI' (Industry-specific).""",
        "metadata": {"category": "framework", "topic": "competitive_analysis", "year": 2026},
    },

    # ── Unit Economics Benchmarks (2026 Real-World Data) ────────────────────────
    {
        "id": "benchmark_saas_unit_economics_2026",
        "content": """SaaS Unit Economics Benchmarks (2026 Edition):
LTV:CAC Ratio: Healthy is now 4:1+. 3:1 is the bare minimum for survival.
CAC Payback Period: Median has stretched to 15-18 months for mid-market. Best-in-class remains < 12 months.
Net Revenue Retention (NRR): Median has compressed to 101%. Top performers: 110-130%. Below 100% is a critical failure signal.
Gross Margin: Software-only should be 75-85%. AI-native startups often see 60-70% due to inference/compute overhead.
Rule of 40: (YoY Growth % + EBITDA Margin %) > 40%. Investors now prioritize the Profit Margin side of this equation.""",
        "metadata": {"category": "benchmark", "topic": "saas_metrics", "year": 2026},
    },
    {
        "id": "benchmark_fundraising_2026",
        "content": """Startup Fundraising Stage Benchmarks (April 2026):
Pre-Seed: Idea/MVP + Team. Raise: $250K-$1M. Valuation: $3M-$6M.
Seed: Early PMF. MRR: $15K-$50K. Raise: $1.5M-$4M. Valuation: $8M-$15M. Focus: Burn Multiple < 2.0.
Series A: Scalable Engine. ARR: $1.5M-$3M (Barrier has risen). Raise: $8M-$20M. Valuation: $25M-$60M.
Series B: Market Leadership. ARR: $5M-$10M. Focus: NRR > 110% and path to profitability.
Note: Valuations in 2026 are 20% lower than the 2021 peak but 15% higher than the 2023-2024 trough.""",
        "metadata": {"category": "benchmark", "topic": "fundraising", "year": 2026},
    },

    # ── Industry Data (2026 Projections & Realities) ───────────────────────────
    {
        "id": "industry_ai_market_2026",
        "content": """AI & Agentic Systems Market (2026):
Global AI market: ~$620B in 2026. The Agentic AI segment (autonomous workflows) is the fastest-growing sub-sector (CAGR 40%).
Key Vertical: 'Vertical AI' (legal, health, construction) is outperforming 'General AI' assistants.
Moat: Proprietary data loops + workflow integration > Model size.
Hardware: Edge AI (running on local devices) has reached 30% of enterprise deployments to reduce latency and data costs.""",
        "metadata": {"category": "industry", "topic": "artificial_intelligence", "year": 2026},
    },
    {
        "id": "industry_healthtech_2026",
        "content": """HealthTech Industry Data (2026):
Global Market: $1.25T. Software now accounts for 48% of the value chain.
Regulatory Moat: FDA 510(k) for AI-driven diagnostics is the primary barrier to entry.
Trends: Longevity tech (bio-hacking), AI-automated nursing workflows, and precision medicine.
Compliance: HIPAA + SOC2 + AI Safety audits are non-negotiable for enterprise sales.""",
        "metadata": {"category": "industry", "topic": "healthtech", "year": 2026},
    },
    {
        "id": "industry_fintech_2026",
        "content": """Fintech Industry Data (2026):
Global Market: $460B. Focus has shifted from 'Payments' to 'AI-Fraud & Identity'.
Neobanks: Median CAC is $45; Breakeven requires $120+ ARPU (Annual Revenue Per User).
B2B Fintech: Infrastructure (Embedded Finance) is the most fundable segment.
Regulation: High scrutiny on 'Shadow Banking' and AI-driven credit underwriting fairness.""",
        "metadata": {"category": "industry", "topic": "fintech", "year": 2026},
    },
    {
        "id": "industry_edtech_2026",
        "content": """EdTech Industry Data (2026):
Global Market: $236B. B2C is declining; B2B (Corporate Upskilling) is 55% of total spend.
Growth Driver: AI-driven adaptive learning (Personalized Tutors) shows 35% higher engagement than video-based courses.
Monetization: Shifting from 'Seat-based' to 'Outcome-based' or 'Skill-verified' licensing.""",
        "metadata": {"category": "industry", "topic": "edtech", "year": 2026},
    },

    # ── Risk & PMF Frameworks ──────────────────────────────────────────
    {
        "id": "framework_pmf_signals_2026",
        "content": """Product-Market Fit (PMF) in 2026:
Strong Signals: Retention curve flattens > 40%. Sean Ellis Test: > 45% 'Very Disappointed'.
The 'Agentic Test': If you turn off your AI agents, does the customer's business process break?
Anti-Signals: High growth but Burn Multiple > 3.0. 'Curiosity Signups' (users try AI for 2 days then churn).
Activation Metric: Time-to-First-Value (TTFV) must be < 5 minutes for SaaS in 2026.""",
        "metadata": {"category": "framework", "topic": "product_market_fit", "year": 2026},
    },
]

def get_seed_documents():
    """Return the full list of knowledge documents for seeding."""
    return KNOWLEDGE_DOCUMENTS
