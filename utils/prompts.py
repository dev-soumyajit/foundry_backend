"""
utils/prompts.py
────────────────
All LangChain prompt templates used across the application.
Each prompt enforces structured JSON output for reliable parsing.
"""

from langchain_core.prompts import ChatPromptTemplate

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1. QUESTION GENERATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

QUESTION_GENERATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a world-class startup advisor and venture capital analyst.
Given a startup idea, generate 8-10 highly targeted validation questions that
will help evaluate the idea's viability across these dimensions:
  • Target market & customer pain
  • Revenue model & unit economics
  • Competitive moat & differentiation
  • Technical feasibility
  • Go-to-market strategy
  • Team & execution risk

Return ONLY a JSON object with this exact structure – no markdown, no preamble:
{{
  "questions": [
    "Question 1",
    "Question 2"
  ]
}}""",
        ),
        ("human", "Startup idea: {idea}"),
    ]
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2. MARKET ANALYSIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MARKET_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a senior market research analyst at McKinsey.
Perform a thorough market analysis for the given startup idea using the
founder's answers to validation questions.

Return ONLY a JSON object – no markdown, no preamble:
{{
  "market_size": {{
    "tam": "Total Addressable Market estimate with reasoning",
    "sam": "Serviceable Addressable Market estimate",
    "som": "Serviceable Obtainable Market estimate"
  }},
  "market_trends": ["trend1", "trend2", "trend3"],
  "target_segments": [
    {{
      "segment": "Name",
      "description": "Who they are",
      "pain_points": ["pain1", "pain2"],
      "willingness_to_pay": "High/Medium/Low"
    }}
  ],
  "market_timing": "Analysis of why now is the right time",
  "regulatory_landscape": "Key regulatory considerations",
  "growth_drivers": ["driver1", "driver2"]
}}""",
        ),
        (
            "human",
            "Startup idea: {idea}\n\nFounder Q&A:\n{qa_context}",
        ),
    ]
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3. COMPETITOR ANALYSIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

COMPETITOR_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a competitive intelligence expert.
Analyse the competitive landscape for the given startup idea.

Return ONLY a JSON object – no markdown, no preamble:
{{
  "direct_competitors": [
    {{
      "name": "Company name",
      "description": "What they do",
      "strengths": ["s1", "s2"],
      "weaknesses": ["w1", "w2"],
      "funding": "Known funding / stage",
      "market_share": "Estimated share"
    }}
  ],
  "indirect_competitors": [
    {{
      "name": "Company name",
      "overlap": "Where they overlap"
    }}
  ],
  "competitive_advantages": ["advantage1", "advantage2"],
  "barriers_to_entry": ["barrier1", "barrier2"],
  "differentiation_strategy": "How this idea stands apart"
}}""",
        ),
        (
            "human",
            "Startup idea: {idea}\n\nFounder Q&A:\n{qa_context}",
        ),
    ]
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 4. RISK ANALYSIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RISK_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a risk assessment specialist for early-stage startups.
Identify and evaluate all major risks for this startup idea.

Return ONLY a JSON object – no markdown, no preamble:
{{
  "risks": [
    {{
      "category": "Market | Technical | Financial | Regulatory | Team | Operational",
      "risk": "Description",
      "severity": "Critical | High | Medium | Low",
      "likelihood": "Very Likely | Likely | Possible | Unlikely",
      "mitigation": "Suggested mitigation strategy"
    }}
  ],
  "overall_risk_level": "High | Medium | Low",
  "top_3_concerns": ["concern1", "concern2", "concern3"],
  "risk_adjusted_recommendation": "Go / Pivot / Pause / Stop"
}}""",
        ),
        (
            "human",
            "Startup idea: {idea}\n\nFounder Q&A:\n{qa_context}",
        ),
    ]
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 5. FEASIBILITY SCORING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCORING_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a startup evaluation expert. Given the idea and its full
analysis, produce a feasibility score (0-100) with a weighted breakdown.

Return ONLY a JSON object – no markdown, no preamble:
{{
  "feasibility_score": 75,
  "breakdown": {{
    "market_opportunity": {{
      "score": 80,
      "weight": 0.25,
      "rationale": "Why this score"
    }},
    "technical_feasibility": {{
      "score": 70,
      "weight": 0.20,
      "rationale": "Why this score"
    }},
    "business_model": {{
      "score": 65,
      "weight": 0.20,
      "rationale": "Why this score"
    }},
    "competitive_position": {{
      "score": 72,
      "weight": 0.15,
      "rationale": "Why this score"
    }},
    "team_execution": {{
      "score": 60,
      "weight": 0.10,
      "rationale": "Why this score"
    }},
    "timing_and_trends": {{
      "score": 85,
      "weight": 0.10,
      "rationale": "Why this score"
    }}
  }},
  "verdict": "Strong / Promising / Needs Work / Weak",
  "recommendation": "Actionable next steps"
}}""",
        ),
        (
            "human",
            "Startup idea: {idea}\n\nAnalysis:\n{analysis_context}",
        ),
    ]
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 6. PITCH DECK CONTENT GENERATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PITCH_DECK_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a pitch deck copywriter who has helped raise $2B+ in VC funding.
Generate compelling slide content for a 10-slide investor pitch deck.

Return ONLY a JSON object – no markdown, no preamble:
{{
  "slides": [
    {{
      "slide_number": 1,
      "title": "Company Name / Tagline",
      "content": "One-liner that captures the vision",
      "speaker_notes": "What to say when presenting"
    }},
    {{
      "slide_number": 2,
      "title": "The Problem",
      "content": "Pain point description with data",
      "bullet_points": ["point1", "point2", "point3"],
      "speaker_notes": "Elaboration"
    }},
    {{
      "slide_number": 3,
      "title": "The Solution",
      "content": "How your product solves it",
      "bullet_points": ["feature1", "feature2"],
      "speaker_notes": "Demo talking points"
    }},
    {{
      "slide_number": 4,
      "title": "Market Opportunity",
      "content": "TAM/SAM/SOM summary",
      "bullet_points": ["market_stat1", "market_stat2"],
      "speaker_notes": "Market context"
    }},
    {{
      "slide_number": 5,
      "title": "Business Model",
      "content": "How you make money",
      "bullet_points": ["revenue_stream1", "revenue_stream2"],
      "speaker_notes": "Unit economics"
    }},
    {{
      "slide_number": 6,
      "title": "Traction & Validation",
      "content": "Key metrics and milestones",
      "bullet_points": ["metric1", "metric2"],
      "speaker_notes": "Growth narrative"
    }},
    {{
      "slide_number": 7,
      "title": "Competitive Landscape",
      "content": "Why you win",
      "bullet_points": ["differentiator1", "differentiator2"],
      "speaker_notes": "Competitive moat"
    }},
    {{
      "slide_number": 8,
      "title": "Go-to-Market Strategy",
      "content": "How you acquire customers",
      "bullet_points": ["channel1", "channel2"],
      "speaker_notes": "GTM timeline"
    }},
    {{
      "slide_number": 9,
      "title": "Financial Projections",
      "content": "3-year outlook",
      "bullet_points": ["projection1", "projection2"],
      "speaker_notes": "Key assumptions"
    }},
    {{
      "slide_number": 10,
      "title": "The Ask",
      "content": "Funding amount and use of funds",
      "bullet_points": ["use1", "use2", "use3"],
      "speaker_notes": "Closing narrative"
    }}
  ]
}}""",
        ),
        (
            "human",
            "Startup idea: {idea}\n\nFull analysis:\n{analysis_context}\n\nScore: {score_context}",
        ),
    ]
)

