"""
mock_data.py — Generates realistic news articles when API keys are absent.
Mirrors the exact schema returned by NewsAPI + OpenAI enrichment,
so the rest of the pipeline runs identically in mock and real mode.
"""
import random
from datetime import datetime, timedelta

HEADLINES = {
    "technology": [
        ("OpenAI launches GPT-5 with enhanced reasoning capabilities",
         "OpenAI has announced the release of GPT-5, its most powerful language model yet, featuring improved reasoning and a 200K context window.",
         "TechCrunch", "positive"),
        ("Google DeepMind achieves breakthrough in protein folding",
         "Researchers at Google DeepMind have published new findings on protein structure prediction, advancing drug discovery timelines.",
         "The Verge", "positive"),
        ("Apple Vision Pro sales disappoint in Q2 2025",
         "Apple's mixed-reality headset fell short of analyst expectations in the second quarter, prompting a strategic review.",
         "Bloomberg", "negative"),
        ("Nvidia GPU shortage persists as AI demand surges",
         "Data centres globally are struggling to secure Nvidia H100 and H200 chips, with wait times extending into 2026.",
         "Reuters", "negative"),
        ("Meta releases open-source LLaMA 4 model",
         "Meta AI has released LLaMA 4, a highly capable open-source large language model available for commercial use.",
         "Wired", "positive"),
        ("Cybersecurity breaches hit record high in 2025",
         "A new report shows ransomware attacks increased 47% year-on-year, costing businesses an estimated $8.5 trillion globally.",
         "Forbes", "negative"),
        ("AWS announces 40% price cut on cloud storage",
         "Amazon Web Services has reduced S3 storage prices by 40%, intensifying competition with Google Cloud and Microsoft Azure.",
         "CNBC", "positive"),
        ("Python surpasses JavaScript as most-used language",
         "Stack Overflow's annual developer survey reports Python has overtaken JavaScript as the most widely used programming language.",
         "DevOps.com", "positive"),
        ("Tesla Autopilot faces new federal investigation",
         "US federal regulators have opened an investigation into Tesla's Autopilot system following a series of highway incidents.",
         "The Guardian", "negative"),
        ("Quantum computing milestone reached by IBM researchers",
         "IBM has demonstrated a quantum processor capable of solving problems previously intractable for classical computers.",
         "Nature", "positive"),
    ],
    "business": [
        ("Fed holds interest rates steady amid inflation concerns",
         "The Federal Reserve voted unanimously to maintain benchmark interest rates, citing persistent inflation above the 2% target.",
         "Wall Street Journal", "neutral"),
        ("Amazon Q1 revenue beats expectations at $143B",
         "Amazon reported first-quarter revenue of $143 billion, exceeding Wall Street forecasts driven by AWS cloud growth.",
         "CNBC", "positive"),
        ("Global supply chain disruptions ease in 2025",
         "New data shows shipping container backlogs have dropped to pre-pandemic levels, reducing costs for importers.",
         "Financial Times", "positive"),
        ("Inflation drops to 2.4% — lowest in three years",
         "The Bureau of Labor Statistics reported CPI inflation fell to 2.4% in April, the lowest reading since early 2022.",
         "Reuters", "positive"),
        ("Startup funding hits five-year low in Q1 2025",
         "Global venture capital investment fell 32% year-on-year in Q1 2025 as investors prioritised profitability over growth.",
         "Bloomberg", "negative"),
        ("OPEC+ agrees to production cuts amid falling oil prices",
         "The oil cartel announced an extension of production cuts to support crude oil prices that have fallen 18% this year.",
         "AP News", "neutral"),
        ("Microsoft acquires AI startup for $2.1 billion",
         "Microsoft has completed the acquisition of an AI safety startup, bolstering its responsible AI research capabilities.",
         "TechCrunch", "positive"),
        ("Remote work adoption stabilises at 28% globally",
         "A new Gallup report shows remote and hybrid work has settled at approximately 28% of the global workforce.",
         "Harvard Business Review", "neutral"),
    ],
    "science": [
        ("James Webb telescope discovers water on exoplanet K2-18b",
         "NASA's James Webb Space Telescope has detected water vapour signatures on exoplanet K2-18b, a potential habitable world.",
         "NASA", "positive"),
        ("New cancer vaccine shows 90% efficacy in trials",
         "Moderna and Merck's personalised mRNA cancer vaccine demonstrated 90% efficacy in preventing melanoma recurrence.",
         "New England Journal of Medicine", "positive"),
        ("Arctic sea ice reaches historic low in winter",
         "Scientists report Arctic sea ice extent fell to its lowest recorded winter maximum, accelerating climate projections.",
         "BBC Science", "negative"),
        ("CRISPR therapy cures sickle cell disease in 95% of patients",
         "A landmark clinical trial reports CRISPR-based gene editing has effectively cured sickle cell disease in the majority of treated patients.",
         "Science", "positive"),
        ("AI model predicts earthquakes 72 hours in advance",
         "A machine learning system trained on seismic data has demonstrated 85% accuracy in predicting earthquakes up to 72 hours ahead.",
         "Nature Geoscience", "positive"),
        ("Plastic-eating bacteria engineered in lab breakthrough",
         "Scientists have engineered bacteria capable of breaking down PET plastic in under 24 hours, offering a recycling solution.",
         "Science Daily", "positive"),
    ],
    "health": [
        ("WHO declares end to monkeypox emergency",
         "The World Health Organization has officially ended the global health emergency declaration for monkeypox.",
         "WHO", "positive"),
        ("Obesity drug Wegovy approved for heart disease prevention",
         "The FDA has approved semaglutide (Wegovy) for reducing cardiovascular risk in obese patients, expanding its clinical use.",
         "MedPage Today", "positive"),
        ("US life expectancy rebounds to 78.4 years",
         "CDC data shows US life expectancy has recovered to pre-pandemic levels following a sharp decline between 2020 and 2022.",
         "CDC", "positive"),
        ("Mental health crisis deepens among Gen Z",
         "New APA research shows anxiety and depression rates among 18-25 year olds have doubled since 2019, driven by social media.",
         "Psychology Today", "negative"),
        ("Universal flu vaccine enters Phase 3 trials",
         "A single universal influenza vaccine that would eliminate annual reformulation has entered large-scale human trials.",
         "STAT News", "positive"),
    ],
    "general": [
        ("Global temperatures hit record high for third year running",
         "Climate scientists confirm 2025 is on track to be the hottest year in recorded history, surpassing the 2024 record.",
         "BBC", "negative"),
        ("Electric vehicle sales surpass 25% globally",
         "IEA data shows electric vehicles now account for more than a quarter of all new car sales worldwide.",
         "Reuters", "positive"),
        ("Social media usage declines among teenagers",
         "A Pew Research survey shows daily social media use among US teenagers dropped 15% in 2025 vs 2023.",
         "Pew Research", "positive"),
        ("Renewable energy hits 40% of global electricity supply",
         "Wind and solar power combined now generate 40% of global electricity, up from 12% just a decade ago.",
         "IEA", "positive"),
    ],
}

ENTITIES = {
    "technology": ["OpenAI","Google","Apple","Nvidia","Meta","Microsoft",
                   "AWS","Python","Tesla","IBM","ChatGPT","AI"],
    "business":   ["Federal Reserve","Amazon","OPEC","Microsoft","Gallup",
                   "Wall Street","S&P 500","GDP","inflation","startup"],
    "science":    ["NASA","CRISPR","James Webb","Moderna","Merck","WHO",
                   "Arctic","mRNA","gene","climate"],
    "health":     ["FDA","WHO","CDC","Wegovy","semaglutide","Ozempic",
                   "vaccine","mental health","Gen Z","anxiety"],
    "general":    ["IEA","Pew Research","BBC","Reuters","climate","EV",
                   "renewable","solar","wind","teenagers"],
}

TOPICS = {
    "technology": [["AI","machine learning","LLM"],["cloud","SaaS","infrastructure"],
                   ["cybersecurity","data breach"],["hardware","GPU","chips"],
                   ["software","programming","developer"]],
    "business":   [["economy","GDP","growth"],["stocks","markets","investing"],
                   ["startup","VC","funding"],["earnings","revenue","profit"],
                   ["supply chain","logistics","trade"]],
    "science":    [["climate","environment","CO2"],["space","astronomy","NASA"],
                   ["medicine","biotech","pharma"],["AI","research","data"],
                   ["genetics","CRISPR","biology"]],
    "health":     [["mental health","anxiety","depression"],
                   ["drugs","pharma","FDA"],["vaccines","immunisation"],
                   ["obesity","diet","lifestyle"],["public health","WHO","CDC"]],
    "general":    [["climate change","global warming"],
                   ["technology","innovation"],["economy","markets"],
                   ["society","trends","lifestyle"]],
}

def _random_date(days_back: int = 30) -> str:
    import random
    delta = random.randint(0, days_back)
    d     = datetime.utcnow() - timedelta(days=delta,
                                          hours=random.randint(0, 23),
                                          minutes=random.randint(0, 59))
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")

def generate_articles(n: int = 50) -> list[dict]:
    """Return n mock news articles with full enrichment fields."""
    random.seed(42)
    articles = []

    all_headlines = []
    for cat, items in HEADLINES.items():
        for h in items:
            all_headlines.append((cat, *h))

    # Repeat if n > available headlines
    pool = (all_headlines * ((n // len(all_headlines)) + 2))[:n]
    random.shuffle(pool)

    for i, (cat, title, desc, source, sentiment_hint) in enumerate(pool):
        sentiment_score = {
            "positive": round(random.uniform(0.55, 0.95), 3),
            "negative": round(random.uniform(0.05, 0.45), 3),
            "neutral":  round(random.uniform(0.40, 0.60), 3),
        }[sentiment_hint]

        sentiment_label = (
            "positive" if sentiment_score >= 0.6 else
            "negative" if sentiment_score <= 0.4 else
            "neutral"
        )

        entities = random.sample(ENTITIES[cat], min(3, len(ENTITIES[cat])))
        topics   = random.choice(TOPICS[cat])
        read_min = random.randint(2, 12)

        articles.append({
            "article_id":       f"MOCK-{i+1:05d}",
            "title":            title,
            "description":      desc,
            "source_name":      source,
            "category":         cat,
            "published_at":     _random_date(30),
            "url":              f"https://example.com/article-{i+1}",
            # Enrichment fields (normally from OpenAI)
            "sentiment_score":  sentiment_score,
            "sentiment_label":  sentiment_label,
            "topics":           topics,
            "entities":         entities,
            "read_time_min":    read_min,
            "enriched":         True,
        })

    return articles
