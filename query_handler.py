"""
query_handler.py — Rule-based query engine for project_knowledge table.

Schema:
  id, project_uid, project_id, project_name, city, district,
  asset_type, knowledge_type, content, version, created_at,
  latitude, longitude
"""

import re
import pandas as pd
from db import run_query_safe

INTENT_REGISTRY = []

def intent(priority, *patterns):
    def decorator(fn):
        for p in patterns:
            INTENT_REGISTRY.append((priority, re.compile(p, re.IGNORECASE), fn))
        return fn
    return decorator

def _fmt(df):
    n = len(df)
    return "No matching records found." if n == 0 else f"Found **{n}** result{'s' if n != 1 else ''}."

# Columns to show by default (exclude embeddings + old columns)
DISPLAY_COLS = [
    "id", "project_name", "city", "district",
    "asset_type", "knowledge_type", "content",
    "version", "created_at", "latitude", "longitude"
]

def clean_df(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only readable columns that exist in the result."""
    cols = [c for c in DISPLAY_COLS if c in df.columns]
    return df[cols] if cols else df


# ── Intents ───────────────────────────────────────────────────────────────────

@intent(100,
    r"detail[s]? (?:of|about|for) (.+)",
    r"tell me about (.+)",
    r"(?:info|information) (?:on|about) (.+)",
    r"show (?:me )?(.+)",
    r"what is (.+)",
    r"(?:find|get|fetch) (.+)",
)
def intent_project_detail(match, query):
    name = match.group(1).strip().rstrip("?.")
    sql = """
        SELECT id, project_name, city, district, asset_type,
               knowledge_type, content, version, created_at, latitude, longitude
        FROM project_knowledge
        WHERE LOWER(project_name) LIKE LOWER(%s)
        ORDER BY project_name, knowledge_type
        LIMIT 100
    """
    df, err = run_query_safe(sql, (f"%{name}%",))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return (
            f"🔍 No project found matching **\"{name}\"**.\n\n"
            "Try: *\"List all projects\"* to see what's available.",
            None
        )
    return f"🏢 Results for **{name.title()}**:\n\n{_fmt(df)}", df


@intent(90,
    r"list all projects?",
    r"show all projects?",
    r"all projects?",
    r"show everything",
    r"what projects? (?:do you have|are available|exist)",
)
def intent_list_all(match, query):
    sql = """
        SELECT DISTINCT project_name, city, district, asset_type, latitude, longitude
        FROM project_knowledge
        ORDER BY project_name
        LIMIT 200
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"📋 All projects in database:\n\n{_fmt(df)}", df


@intent(88,
    r"list all (?:unique )?project names?",
    r"project names? only",
    r"names? of all projects?",
)
def intent_project_names(match, query):
    sql = """
        SELECT DISTINCT project_name, city, asset_type
        FROM project_knowledge
        ORDER BY project_name
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"📋 Unique project names:\n\n{_fmt(df)}", df


@intent(85,
    r"projects? in ([a-zA-Z][a-zA-Z\s]{1,})",
    r"(?:properties|assets?) in ([a-zA-Z][a-zA-Z\s]{1,})",
    r"([a-zA-Z][a-zA-Z\s]{2,}) projects?",
    r"([a-zA-Z][a-zA-Z\s]{2,}) city",
)
def intent_by_city(match, query):
    city = match.group(1).strip().rstrip("?.")
    stop = {"the","a","an","all","my","your","this","that","any","our"}
    if city.lower() in stop:
        return None, None
    p = f"%{city}%"
    sql = """
        SELECT DISTINCT project_name, city, district, asset_type, latitude, longitude
        FROM project_knowledge
        WHERE LOWER(city) LIKE LOWER(%s)
           OR LOWER(district) LIKE LOWER(%s)
        ORDER BY project_name
        LIMIT 100
    """
    df, err = run_query_safe(sql, (p, p))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"📍 No projects found in **{city.title()}**.", None
    return f"📍 Projects in **{city.title()}**:\n\n{_fmt(df)}", df


@intent(80,
    r"(?:asset[_\s]?type|type)[:\s]+([a-zA-Z_][a-zA-Z_\s]{1,})",
    r"([a-zA-Z_]+) asset[s]?",
    r"([a-zA-Z_\s]+) type projects?",
)
def intent_by_asset_type(match, query):
    atype = match.group(1).strip().rstrip("?.")
    p = f"%{atype.replace(' ', '_')}%"
    p2 = f"%{atype}%"
    sql = """
        SELECT DISTINCT project_name, city, district, asset_type, latitude, longitude
        FROM project_knowledge
        WHERE LOWER(asset_type) LIKE LOWER(%s)
           OR LOWER(asset_type) LIKE LOWER(%s)
        ORDER BY project_name
        LIMIT 100
    """
    df, err = run_query_safe(sql, (p, p2))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"🏗️ No projects found with asset type **{atype}**.", None
    return f"🏗️ **{atype.title()}** projects:\n\n{_fmt(df)}", df


@intent(78,
    r"mixed.?use",
    r"residential",
    r"commercial",
    r"hospitality",
    r"retail",
    r"office",
    r"industrial",
    r"financial.?district",
    r"beachfront",
)
def intent_asset_keyword(match, query):
    kw = match.group(0).replace(" ", "_").replace("-", "_").lower()
    p = f"%{kw}%"
    p2 = f"%{match.group(0).lower()}%"
    sql = """
        SELECT DISTINCT project_name, city, district, asset_type, latitude, longitude
        FROM project_knowledge
        WHERE LOWER(asset_type) LIKE LOWER(%s)
           OR LOWER(asset_type) LIKE LOWER(%s)
        ORDER BY project_name
        LIMIT 100
    """
    df, err = run_query_safe(sql, (p, p2))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"No projects found with type matching **{match.group(0)}**.", None
    return f"🏗️ **{match.group(0).title()}** projects:\n\n{_fmt(df)}", df


@intent(75,
    r"knowledge[_\s]?type[:\s]+([a-zA-Z_][a-zA-Z_\s]{1,})",
    r"(?:overview|footfall|tenant[_\s]?mix|anchor|competition|catchment|demographics|parking|amenities?|sustainability|accessibility)",
)
def intent_by_knowledge_type(match, query):
    ktype = match.group(0).strip().replace(" ", "_").lower()
    p = f"%{ktype}%"
    sql = """
        SELECT id, project_name, city, district, asset_type, knowledge_type, content, created_at
        FROM project_knowledge
        WHERE LOWER(knowledge_type) LIKE LOWER(%s)
        ORDER BY project_name
        LIMIT 100
    """
    df, err = run_query_safe(sql, (p,))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"No records found with knowledge type **{ktype}**.", None
    return f"📄 Records with knowledge type **{ktype}**:\n\n{_fmt(df)}", df


@intent(70,
    r"district[:\s]+([a-zA-Z][a-zA-Z\s]{1,})",
    r"in ([a-zA-Z][a-zA-Z\s]{2,}) district",
    r"([a-zA-Z][a-zA-Z\s]{2,}) area",
)
def intent_by_district(match, query):
    district = match.group(1).strip().rstrip("?.")
    stop = {"the","a","an","all","my","your","this","that"}
    if district.lower() in stop:
        return None, None
    p = f"%{district}%"
    sql = """
        SELECT DISTINCT project_name, city, district, asset_type, latitude, longitude
        FROM project_knowledge
        WHERE LOWER(district) LIKE LOWER(%s)
        ORDER BY project_name
        LIMIT 100
    """
    df, err = run_query_safe(sql, (p,))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"📍 No projects found in district **{district.title()}**.", None
    return f"📍 Projects in **{district.title()}** district:\n\n{_fmt(df)}", df


@intent(65,
    r"(?:list|show) (?:all )?cities",
    r"which cities",
    r"available cities",
    r"what cities",
)
def intent_list_cities(match, query):
    sql = """
        SELECT city, COUNT(DISTINCT project_name) AS project_count
        FROM project_knowledge
        WHERE city IS NOT NULL
        GROUP BY city
        ORDER BY project_count DESC
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"📍 Cities in database:\n\n{_fmt(df)}", df


@intent(65,
    r"(?:list|show) (?:all )?asset types?",
    r"which asset types?",
    r"what types? (?:of )?(?:assets?|properties|projects?)",
    r"types? available",
)
def intent_list_asset_types(match, query):
    sql = """
        SELECT asset_type, COUNT(DISTINCT project_name) AS project_count
        FROM project_knowledge
        WHERE asset_type IS NOT NULL
        GROUP BY asset_type
        ORDER BY project_count DESC
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"🏗️ Asset types in database:\n\n{_fmt(df)}", df


@intent(65,
    r"(?:list|show) (?:all )?knowledge types?",
    r"which knowledge types?",
    r"what knowledge",
)
def intent_list_knowledge_types(match, query):
    sql = """
        SELECT knowledge_type, COUNT(*) AS record_count
        FROM project_knowledge
        WHERE knowledge_type IS NOT NULL
        GROUP BY knowledge_type
        ORDER BY record_count DESC
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"📄 Knowledge types in database:\n\n{_fmt(df)}", df


@intent(60,
    r"(?:list|show) (?:all )?districts?",
    r"which districts?",
    r"available districts?",
)
def intent_list_districts(match, query):
    sql = """
        SELECT district, city, COUNT(DISTINCT project_name) AS project_count
        FROM project_knowledge
        WHERE district IS NOT NULL
        GROUP BY district, city
        ORDER BY city, project_count DESC
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"📍 Districts in database:\n\n{_fmt(df)}", df


@intent(55,
    r"how many (?:projects?|records?|entries|rows)",
    r"total (?:projects?|records?|count)",
    r"count (?:of )?(?:projects?|records?)",
)
def intent_count(match, query):
    sql = """
        SELECT
            COUNT(*)                        AS total_records,
            COUNT(DISTINCT project_name)    AS unique_projects,
            COUNT(DISTINCT city)            AS cities,
            COUNT(DISTINCT asset_type)      AS asset_types
        FROM project_knowledge
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    row = df.iloc[0]
    msg = (
        f"📊 **Database Summary**\n\n"
        f"- Total records: **{row['total_records']}**\n"
        f"- Unique projects: **{row['unique_projects']}**\n"
        f"- Cities covered: **{row['cities']}**\n"
        f"- Asset types: **{row['asset_types']}**"
    )
    return msg, None


@intent(50,
    r"latest|recent|newest",
    r"last (?:added|created|updated)",
)
def intent_latest(match, query):
    sql = """
        SELECT id, project_name, city, district, asset_type, knowledge_type, created_at
        FROM project_knowledge
        ORDER BY created_at DESC
        LIMIT 20
    """
    df, err = run_query_safe(sql)
    if err:
        return f"⚠️ Database error: `{err}`", None
    return f"🕒 Most recently added records:\n\n{_fmt(df)}", df


@intent(45,
    r"(?:near|around|close to|location of|coordinates of|where is) (.+)",
    r"map (?:of )?(.+)",
    r"lat(?:itude)?.*(?:long(?:itude)?)?.*(.+)",
)
def intent_location(match, query):
    name = match.group(1).strip().rstrip("?.")
    sql = """
        SELECT DISTINCT project_name, city, district, latitude, longitude
        FROM project_knowledge
        WHERE LOWER(project_name) LIKE LOWER(%s)
           AND latitude IS NOT NULL AND longitude IS NOT NULL
        ORDER BY project_name
        LIMIT 50
    """
    df, err = run_query_safe(sql, (f"%{name}%",))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"📍 No location data found for **{name}**.", None
    return f"📍 Location data for **{name.title()}**:\n\n{_fmt(df)}", df


@intent(40,
    r"search (?:for )?(.+)",
    r"find (?:me )?(.+)",
    r"lookup (.+)",
    r"query (.+)",
)
def intent_search(match, query):
    term = match.group(1).strip().rstrip("?.")
    p = f"%{term}%"
    sql = """
        SELECT id, project_name, city, district, asset_type, knowledge_type,
               LEFT(content, 300) AS content_preview, created_at
        FROM project_knowledge
        WHERE LOWER(project_name) LIKE LOWER(%s)
           OR LOWER(city)         LIKE LOWER(%s)
           OR LOWER(district)     LIKE LOWER(%s)
           OR LOWER(asset_type)   LIKE LOWER(%s)
           OR LOWER(content)      LIKE LOWER(%s)
        ORDER BY project_name
        LIMIT 50
    """
    df, err = run_query_safe(sql, (p, p, p, p, p))
    if err:
        return f"⚠️ Database error: `{err}`", None
    if df.empty:
        return f"🔍 No results found for **\"{term}\"**.", None
    return f"🔍 Search results for **\"{term}\"**:\n\n{_fmt(df)}", df


@intent(30,
    r"(?:hi|hello|hey|howdy)",
    r"good (?:morning|afternoon|evening)",
)
def intent_greet(match, query):
    return (
        "👋 Hello! I'm **PropBot** — your real estate intelligence assistant.\n\n"
        "Here's what you can ask:\n"
        "- *\"Show details of King Abdullah Financial District\"*\n"
        "- *\"Projects in Riyadh\"*\n"
        "- *\"Mixed use projects\"*\n"
        "- *\"List all cities\"*\n"
        "- *\"Overview of Roshn Front\"*\n"
        "- *\"How many projects\"*\n"
        "- Type **help** for all commands.",
        None
    )


@intent(20,
    r"\bhelp\b",
    r"what can you do",
    r"commands?",
)
def intent_help(match, query):
    return (
        "🤖 **PropBot Help — project_knowledge table**\n\n"
        "**By Project Name:**\n"
        "  *\"Details of King Abdullah Financial District\"*\n"
        "  *\"Tell me about Marassi Views\"*\n\n"
        "**By City:**\n"
        "  *\"Projects in Riyadh\"*\n"
        "  *\"Projects in Bahrain\"*\n\n"
        "**By District:**\n"
        "  *\"Projects in Al Aqeeq district\"*\n\n"
        "**By Asset Type:**\n"
        "  *\"Mixed use projects\"*\n"
        "  *\"Residential projects\"*\n"
        "  *\"List all asset types\"*\n\n"
        "**By Knowledge Type:**\n"
        "  *\"Overview records\"*\n"
        "  *\"Tenant mix records\"*\n"
        "  *\"Footfall drivers\"*\n"
        "  *\"List all knowledge types\"*\n\n"
        "**Lists & Stats:**\n"
        "  *\"List all projects\"*\n"
        "  *\"List all cities\"*\n"
        "  *\"How many projects\"*\n"
        "  *\"Latest records\"*\n\n"
        "**Location:**\n"
        "  *\"Where is Roshn Front\"*\n\n"
        "**Full Text Search:**\n"
        "  *\"Search for Deloitte\"*\n"
        "  *\"Find projects with beach\"*",
        None
    )


# ── Main dispatcher ───────────────────────────────────────────────────────────

def handle_query(user_query: str):
    for priority, pattern, handler in sorted(INTENT_REGISTRY, key=lambda x: -x[0]):
        match = pattern.search(user_query)
        if match:
            result = handler(match, user_query)
            if result and result[0] is not None:
                return result

    # Fuzzy fallback — search across all text columns + content
    words = [w for w in user_query.lower().split() if len(w) > 2]
    if words:
        p = f"%{words[0]}%"
        sql = """
            SELECT id, project_name, city, district, asset_type,
                   knowledge_type, LEFT(content, 300) AS content_preview, created_at
            FROM project_knowledge
            WHERE LOWER(project_name) LIKE %s
               OR LOWER(city)         LIKE %s
               OR LOWER(district)     LIKE %s
               OR LOWER(asset_type)   LIKE %s
               OR LOWER(content)      LIKE %s
            ORDER BY project_name
            LIMIT 50
        """
        df, err = run_query_safe(sql, (p, p, p, p, p))
        if err:
            return f"⚠️ Database error: `{err}`", None
        if not df.empty:
            return f"🔍 Results for **\"{user_query}\"**:\n\n{_fmt(df)}", df

    return (
        "🤔 I didn't understand that. Try:\n"
        "- *\"Show details of [project name]\"*\n"
        "- *\"Projects in [city]\"*\n"
        "- *\"List all projects\"*\n"
        "- Type **help** to see all commands.",
        None
    )