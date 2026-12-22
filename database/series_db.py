# Don't Remove Credit @VJ_Botz
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import re
import time
import asyncio
import logging
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher
from bson import ObjectId
import motor.motor_asyncio
from pymongo.errors import DuplicateKeyError

from info import OTHER_DB_URI, DATABASE_NAME

logger = logging.getLogger(__name__)

# ─── Motor async client ────────────────────────────────────────────────────────
_client = motor.motor_asyncio.AsyncIOMotorClient(OTHER_DB_URI)
_db = _client[DATABASE_NAME]

series_col   = _db["series"]
sfiles_col   = _db["series_files"]
sbatch_col   = _db["series_batches"]
temp_reqs_col = _db["temp_requests"]
settings_col = _db["settings"]
announcements_col = _db["announcements"]
super_movies_col = _db["super_movies"]


# ─── Helpers ──────────────────────────────────────────────────────────────────
EMOJI_PATTERN = re.compile(
    r"[\U00010000-\U0010ffff\u200d\ufe0f\ufe0e\u2600-\u27bf\u2300-\u23ff\u2b50\u2b55\u2934\u2935\u3030\u303d\u3297\u3299]+",
    flags=re.UNICODE
)

def clean_series_title(title: str) -> str:
    """
    Cleans prefix markers, markdown formatting, decorative symbols, and noise
    from a Series/Movie title while PRESERVING alphanumeric title words and
    legitimate title punctuation: &, !, ?, :, ', -, ., ,, (, )
    """
    if not title:
        return ""
    try:
        from utils import strip_file_prefix_markers
        title = strip_file_prefix_markers(title)
    except Exception:
        pass
    # Remove HTML tags if present (e.g. <b>title</b>)
    cleaned = re.sub(r"<[^>]+>", " ", title)
    # Remove markdown formatting characters and decorative symbols
    # PRESERVES legitimate title punctuation & symbols: &, !, ?, :, ', -, ., ,, (, )
    cleaned = re.sub(r"[\*\_`~|#\[\]\{\}<>/\\@$%^+=;\"]", " ", cleaned)
    # Remove emojis & non-printable symbols
    cleaned = EMOJI_PATTERN.sub(" ", cleaned)
    # Collapse multiple spaces and strip
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _normalize(name: str) -> str:
    """Lowercase, clean title symbols and extra spaces — used for search."""
    cleaned = clean_series_title(name)
    return cleaned.lower()


def make_series_key(title: str) -> str:
    """
    Generate a URL-safe normalized key from series title for /start deep link.
    e.g., "Stranger Things" -> "stranger_things"
    "Money Heist: Korea" -> "money_heist_korea"
    """
    if not title:
        return ""
    cleaned = clean_series_title(title)
    key = re.sub(r"[^a-zA-Z0-9]+", "_", cleaned).strip("_").lower()
    return key or "series"


_indexes_ensured = False

async def _ensure_indexes():
    """Create useful indexes once at startup."""
    global _indexes_ensured
    if _indexes_ensured:
        return
    _indexes_ensured = True
    try:
        await series_col.create_index("normalized_name")
        await series_col.create_index("series_key")
        await series_col.create_index([("status", 1), ("created_at", -1)])
        await super_movies_col.create_index("normalized_title")
        await super_movies_col.create_index([("status", 1), ("created_at", -1)])
        await announcements_col.create_index("series_id", unique=True)
        await sfiles_col.create_index(
            [("series_id", 1), ("language", 1), ("season", 1), ("episode", 1), ("quality", 1)]
        )
        await sbatch_col.create_index(
            [("series_id", 1), ("language", 1), ("season", 1), ("quality", 1)]
        )
        # TTL index for temporary requests (expires after 1 hour)
        await temp_reqs_col.create_index("created_at", expireAfterSeconds=3600)
    except Exception as e:
        logger.warning(f"Series DB index creation: {e}")


# ─── In-Memory Active Cache with TTL ──────────────────────────────────────────
_ACTIVE_MOVIES_CACHE = None
_ACTIVE_MOVIES_CACHE_TIME = 0.0
_ACTIVE_SERIES_CACHE = None
_ACTIVE_SERIES_CACHE_TIME = 0.0

async def get_cached_active_movies(ttl: float = 30.0) -> list[dict]:
    global _ACTIVE_MOVIES_CACHE, _ACTIVE_MOVIES_CACHE_TIME
    try:
        now = time.monotonic()
        if _ACTIVE_MOVIES_CACHE is not None and (now - _ACTIVE_MOVIES_CACHE_TIME) < ttl:
            return _ACTIVE_MOVIES_CACHE
        cursor = super_movies_col.find({"status": {"$ne": "deleted"}})
        _ACTIVE_MOVIES_CACHE = [doc async for doc in cursor]
        _ACTIVE_MOVIES_CACHE_TIME = now
        return _ACTIVE_MOVIES_CACHE
    except Exception as e:
        logger.debug(f"[CACHE ACTIVE MOVIES ERROR] {e}")
        try:
            cursor = super_movies_col.find({"status": {"$ne": "deleted"}})
            return [doc async for doc in cursor]
        except Exception:
            return []

async def get_cached_active_series(ttl: float = 30.0) -> list[dict]:
    global _ACTIVE_SERIES_CACHE, _ACTIVE_SERIES_CACHE_TIME
    try:
        now = time.monotonic()
        if _ACTIVE_SERIES_CACHE is not None and (now - _ACTIVE_SERIES_CACHE_TIME) < ttl:
            return _ACTIVE_SERIES_CACHE
        cursor = series_col.find({"status": {"$ne": "deleted"}})
        _ACTIVE_SERIES_CACHE = await cursor.to_list(length=2000)
        _ACTIVE_SERIES_CACHE_TIME = now
        return _ACTIVE_SERIES_CACHE
    except Exception as e:
        logger.debug(f"[CACHE ACTIVE SERIES ERROR] {e}")
        try:
            cursor = series_col.find({"status": {"$ne": "deleted"}})
            return await cursor.to_list(length=2000)
        except Exception:
            return []

def invalidate_active_filters_cache():
    global _ACTIVE_MOVIES_CACHE, _ACTIVE_MOVIES_CACHE_TIME, _ACTIVE_SERIES_CACHE, _ACTIVE_SERIES_CACHE_TIME
    _ACTIVE_MOVIES_CACHE = None
    _ACTIVE_MOVIES_CACHE_TIME = 0.0
    _ACTIVE_SERIES_CACHE = None
    _ACTIVE_SERIES_CACHE_TIME = 0.0


# ─── Series CRUD ──────────────────────────────────────────────────────────────

async def create_series(data: dict) -> str:
    """
    Insert a new series document with a cleaned canonical title.
    data keys: name, year, genre, description, poster,
                languages, seasons, qualities, created_by, coming_soon, status, aliases
    Returns the new _id string.
    """
    clean_name = clean_series_title(data.get("name", ""))
    is_cs = bool(data.get("coming_soon", False) or data.get("status") == "coming_soon")
    status = "coming_soon" if is_cs else "active"

    gen_aliases = generate_smart_aliases(clean_name)
    user_aliases = [normalize_search_text(a) for a in data.get("aliases", []) if a]
    search_aliases = list(dict.fromkeys(user_aliases + gen_aliases))

    doc = {
        "name": clean_name,
        "normalized_name": _normalize(clean_name),
        "series_key": make_series_key(clean_name),
        "year": str(data.get("year", "N/A")),
        "genre": data.get("genre", "N/A"),
        "rating": str(data.get("rating", "")),
        "description": data.get("description", ""),
        "poster": data.get("poster", ""),
        "posters": data.get("posters") or ([data.get("poster")] if data.get("poster") else []),
        "imdb_id": data.get("imdb_id", ""),
        "tmdb_id": data.get("tmdb_id", ""),
        "original_language": data.get("original_language", ""),
        "languages": data.get("languages", []),
        "seasons": data.get("seasons", []),
        "qualities": data.get("qualities", []),
        "season_modes": data.get("season_modes", {}),
        "aliases": user_aliases,
        "generated_aliases": gen_aliases,
        "search_aliases": search_aliases,
        "created_by": data.get("created_by"),
        "announcement_sent": False,
        "coming_soon": is_cs,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "status": status,
    }

    existing = None
    if doc.get("imdb_id"):
        existing = await series_col.find_one({"imdb_id": doc["imdb_id"], "status": {"$ne": "deleted"}})
    if not existing and doc.get("tmdb_id"):
        existing = await series_col.find_one({"tmdb_id": doc["tmdb_id"], "status": {"$ne": "deleted"}})
    if not existing:
        existing = await series_col.find_one({"normalized_name": doc["normalized_name"], "year": doc["year"], "status": {"$ne": "deleted"}})
    if not existing:
        existing = await series_col.find_one({"normalized_name": doc["normalized_name"], "year": {"$in": ["N/A", "", None, doc["year"]]}, "status": {"$ne": "deleted"}})
    if not existing:
        existing = await series_col.find_one({"normalized_name": doc["normalized_name"], "status": {"$ne": "deleted"}})

    if existing:
        merged_seasons = sorted(list(set((existing.get("seasons") or []) + (doc.get("seasons") or []))))
        merged_langs = list(dict.fromkeys((existing.get("languages") or []) + (doc.get("languages") or [])))
        merged_quals = list(dict.fromkeys((existing.get("qualities") or []) + (doc.get("qualities") or [])))
        merged_posters = list(dict.fromkeys((existing.get("posters") or []) + (doc.get("posters") or [])))
        merged_user_aliases = list(dict.fromkeys((existing.get("aliases") or []) + user_aliases))
        merged_gen_aliases = list(dict.fromkeys(generate_smart_aliases(doc["name"] or existing.get("name"))))

        was_cs = is_filter_coming_soon(existing)
        new_status = "active" if merged_seasons else (doc.get("status") or existing.get("status", "active"))
        new_cs = False if merged_seasons else (is_cs if "coming_soon" in data else existing.get("coming_soon", False))

        if was_cs and merged_seasons:
            logger.info(
                f"[COMING SOON ACTIVATED]\n"
                f"type=series\n"
                f"filter_id={existing['_id']}\n"
                f"status=active"
            )

        update_fields = {
            "name": doc["name"] or existing.get("name"),
            "year": doc["year"] if doc["year"] != "N/A" else existing.get("year", "N/A"),
            "genre": doc["genre"] if doc["genre"] != "N/A" else existing.get("genre", "N/A"),
            "rating": doc["rating"] or existing.get("rating", ""),
            "poster": doc["poster"] or existing.get("poster", ""),
            "posters": merged_posters if merged_posters else (doc.get("posters") or existing.get("posters") or []),
            "description": doc["description"] or existing.get("description", ""),
            "imdb_id": doc.get("imdb_id") or existing.get("imdb_id", ""),
            "tmdb_id": doc.get("tmdb_id") or existing.get("tmdb_id", ""),
            "original_language": doc.get("original_language") or existing.get("original_language", ""),
            "languages": merged_langs,
            "seasons": merged_seasons,
            "qualities": merged_quals,
            "aliases": merged_user_aliases,
            "generated_aliases": merged_gen_aliases,
            "search_aliases": list(dict.fromkeys(merged_user_aliases + merged_gen_aliases)),
            "coming_soon": new_cs,
            "status": new_status,
            "updated_at": datetime.utcnow(),
        }
        await series_col.update_one({"_id": existing["_id"]}, {"$set": update_fields})
        invalidate_active_filters_cache()
        return str(existing["_id"])

    result = await series_col.insert_one(doc)
    invalidate_active_filters_cache()
    return str(result.inserted_id)


async def get_series(series_id: str) -> dict | None:
    """Fetch a series by its string _id, ObjectId, short 8-char id, or key."""
    try:
        raw_id = str(series_id or "").strip()
        if not raw_id:
            return None
        doc = None
        if ObjectId.is_valid(raw_id):
            doc = await series_col.find_one({"_id": ObjectId(raw_id)})
        if not doc:
            doc = await series_col.find_one({"_id": raw_id})
        if not doc and len(raw_id) == 8:
            doc = await series_col.find_one({
                "$expr": {
                    "$regexMatch": {
                        "input": {"$toString": "$_id"},
                        "regex": f"{re.escape(raw_id)}$",
                        "options": "i"
                    }
                },
                "status": {"$ne": "deleted"}
            })
        if not doc:
            doc = await series_col.find_one({"series_key": raw_id, "status": {"$ne": "deleted"}})
        if doc and doc.get("status") == "deleted":
            return None
        return doc
    except Exception:
        return None


async def get_series_by_name(normalized_name: str) -> dict | None:
    """Exact-match on normalized_name."""
    return await series_col.find_one({"normalized_name": normalized_name, "status": {"$ne": "deleted"}})


async def get_series_by_key(series_key: str) -> dict | None:
    """
    Lookup a series document by key or ID.
    Supports exact series_key, normalized_name, and ObjectId lookups.
    """
    key = str(series_key or "").strip()
    if not key:
        return None
    # 1. Match series_key directly
    doc = await series_col.find_one({"series_key": key, "status": {"$ne": "deleted"}})
    if doc:
        return doc
    # 2. Match normalized_name
    norm_name = _normalize(key)
    if norm_name:
        doc = await series_col.find_one({"normalized_name": norm_name, "status": {"$ne": "deleted"}})
        if doc:
            return doc
    # 3. Match ObjectId if valid
    if len(key) == 24:
        try:
            doc = await series_col.find_one({"_id": ObjectId(key), "status": {"$ne": "deleted"}})
            if doc:
                return doc
        except Exception:
            pass
    # 4. Fallback search by fuzzy / regex
    matches = await search_series(norm_name)
    if matches:
        return matches[0]
    return None


def normalize_search_text(text: str) -> str:
    """
    Standardizes search text:
    - NFKD Unicode normalization (stripping accents/diacritics)
    - Lowercase
    - Expands '&' to ' and ' so '&' and 'and' normalize identically
    - Replaces apostrophes, hyphens, and non-alphanumeric punctuation with spaces
    - Collapses multiple whitespace to single space
    - Preserves letters and digits
    """
    if not text:
        return ""
    text_str = str(text)
    text_nfkd = unicodedata.normalize("NFKD", text_str)
    text_clean = "".join(c for c in text_nfkd if not unicodedata.combining(c))
    
    # Expand ampersand to ' and ' so '&' and 'and' normalize identically
    text_clean = re.sub(r"&", " and ", text_clean)
    # Remove apostrophes (e.g. Spider-Man's -> spidermans or spider mans)
    text_clean = re.sub(r"[''`’‘]", "", text_clean)
    # Replace hyphens, underscores, dots, and symbols with spaces
    text_clean = re.sub(r"[-–—_./\\+\[\]\(\)\{\}:;!?,#]+", " ", text_clean)
    # Strip any remaining non-alphanumeric (keep unicode word characters and digits)
    text_clean = re.sub(r"[^\w\s]", " ", text_clean)
    # Collapse multiple spaces and lowercase
    return re.sub(r"\s+", " ", text_clean).strip().lower()

_normalize = normalize_search_text
normalize_movie_search_title = normalize_search_text


def is_filter_coming_soon(filter_doc: dict) -> bool:
    """Check if a Movie or Series filter document is marked as Coming Soon."""
    if not filter_doc or not isinstance(filter_doc, dict):
        return False
    if filter_doc.get("coming_soon") is True or filter_doc.get("is_coming_soon") is True:
        return True
    if str(filter_doc.get("status", "")).lower() == "coming_soon":
        return True
    return False


def _token_similarity(q_token: str, t_token: str) -> float:
    """Calculates similarity between a query token and a title token."""
    if q_token == t_token:
        return 1.0
    
    # Prefix matching
    if t_token.startswith(q_token) and len(q_token) >= 3:
        prefix_ratio = len(q_token) / len(t_token)
        return max(0.80 + (0.20 * prefix_ratio), SequenceMatcher(None, q_token, t_token).ratio())
        
    if q_token.startswith(t_token) and len(t_token) >= 3:
        prefix_ratio = len(t_token) / len(q_token)
        return max(0.75 + (0.25 * prefix_ratio), SequenceMatcher(None, q_token, t_token).ratio())

    # Fuzzy edit similarity
    return SequenceMatcher(None, q_token, t_token).ratio()


COMMON_STOPWORDS = {
    "the", "more", "a", "an", "and", "or", "of", "in", "to", "for", "with",
    "on", "at", "by", "from", "up", "about", "into", "over", "after", "is",
    "are", "was", "were", "be", "been", "being", "have", "has", "had", "do",
    "does", "did", "but", "if", "then", "else", "when", "where", "why", "how",
    "all", "any", "both", "each", "few", "other", "some", "such", "no", "nor",
    "not", "only", "own", "same", "so", "than", "too", "very", "can", "will",
    "just", "should", "now", "it", "its", "this", "that", "these", "those"
}


def generate_smart_aliases(title: str) -> list[str]:
    """
    Generates smart search aliases and initialisms from title.
    E.g.
    'Bethlehem Kudumba Unit' -> ['bku']
    'The Great Indian Kitchen' -> ['gik', 'tgik', 'great indian kitchen']
    'Spider-Man: No Way Home' -> ['smnwh']
    'Fast & Furious' -> ['faf', 'ff', 'fast furious']
    Filters out bad/ambiguous aliases (pure numbers, single characters, common short words).
    """
    if not title:
        return []
    
    norm = normalize_search_text(title)
    if not norm:
        return []
        
    words = [w for w in norm.split() if w]
    aliases = set()

    # If title has 'and', also generate alias without 'and' (e.g. 'fast and furious' -> 'fast furious')
    if " and " in f" {norm} ":
        no_and = re.sub(r"\band\b", " ", norm)
        no_and_clean = re.sub(r"\s+", " ", no_and).strip()
        if no_and_clean and no_and_clean != norm:
            aliases.add(no_and_clean)
    
    # 1. Multi-word initialism (>= 2 words)
    if len(words) >= 2:
        full_init = "".join(w[0] for w in words if w)
        if len(full_init) >= 2 and not full_init.isdigit():
            aliases.add(full_init)
            
        # Initialism without stopwords (e.g. "The Great Indian Kitchen" -> "gik", "Fast and Furious" -> "ff")
        non_stop_words = [w for w in words if w not in COMMON_STOPWORDS]
        if len(non_stop_words) >= 2 and len(non_stop_words) < len(words):
            non_stop_init = "".join(w[0] for w in non_stop_words if w)
            if len(non_stop_init) >= 2 and not non_stop_init.isdigit():
                aliases.add(non_stop_init)
            aliases.add(" ".join(non_stop_words))
            
    return sorted(list(aliases))


def compute_smart_search_score(query: str, target_title: str, aliases: list[str] = None, target_year: str = None, query_year: str = None) -> tuple[bool, float, str]:
    """
    Computes a smart confidence match score (0-100) between query and target title + aliases.
    Returns (is_match, score, match_type).
    Confidence scoring model:
      - Exact normalized match: 100.0
      - Exact alias match: 98.0
      - Token permutation / strong token match: 90.0 - 95.0
      - Fuzzy / typo match: 80.0 - 92.0
      - Year bonus: +15.0 for exact year match, -35.0 penalty for conflicting year.
    Threshold for match: >= 75.0
    """
    if not query or not target_title:
        return False, 0.0, "none"
        
    q_norm = normalize_search_text(query)
    t_norm = normalize_search_text(target_title)
    if not q_norm or not t_norm:
        return False, 0.0, "none"

    # Year detection
    extracted_q_year = query_year
    if not extracted_q_year:
        q_year_m = re.search(r"\b(19\d{2}|20\d{2})\b", query)
        extracted_q_year = q_year_m.group(1) if q_year_m else None

    extracted_t_year = target_year
    if not extracted_t_year:
        t_year_m = re.search(r"\b(19\d{2}|20\d{2})\b", target_title)
        extracted_t_year = t_year_m.group(1) if t_year_m else None

    # Strip year from comparison strings
    q_base = re.sub(r"\b(19\d{2}|20\d{2})\b", "", q_norm).strip()
    q_base = re.sub(r"\s+", " ", q_base) if q_base else q_norm
    
    t_base = re.sub(r"\b(19\d{2}|20\d{2})\b", "", t_norm).strip()
    t_base = re.sub(r"\s+", " ", t_base) if t_base else t_norm

    score = 0.0
    match_type = "none"

    # 1. Exact Match
    if q_norm == t_norm or q_base == t_base:
        score = 100.0
        match_type = "exact"
    elif score < 99.0:
        q_no_and = re.sub(r"\s+", " ", re.sub(r"\band\b", " ", q_norm)).strip()
        t_no_and = re.sub(r"\s+", " ", re.sub(r"\band\b", " ", t_norm)).strip()
        if q_no_and and (q_no_and == t_norm or q_norm == t_no_and or q_no_and == t_no_and):
            score = 99.0
            match_type = "exact_and_variant"

    # 2. Alias / Initialism Match
    if score < 98.0:
        all_aliases = set(aliases or []) | set(generate_smart_aliases(target_title))
        norm_aliases = {normalize_search_text(a) for a in all_aliases if a}
        if q_norm in norm_aliases or q_base in norm_aliases:
            score = 98.0
            match_type = "alias"

    # 3. Token-aware & Permutation Match
    q_words = [w for w in q_base.split() if w]
    t_words = [w for w in t_base.split() if w]

    if score < 95.0 and q_words and t_words:
        # Check single stopword guard
        if len(q_words) == 1 and q_words[0] in COMMON_STOPWORDS:
            if q_words[0] == t_norm or q_words[0] == t_base:
                score = 100.0
                match_type = "exact"
        else:
            # Token permutation (same words, different order: e.g. Kudumba Bethlehem Unit)
            if sorted(q_words) == sorted(t_words):
                score = 95.0
                match_type = "token_permutation"
            # All query words present exactly in target
            elif len(q_words) >= 2 and all(qw in t_words for qw in q_words):
                score = 88.0 + (len(q_words) / len(t_words)) * 6.0
                match_type = "token_subset"
            else:
                # Token-level fuzzy matching
                token_sims = []
                for qw in q_words:
                    best_sim = 0.0
                    for tw in t_words:
                        sim = _token_similarity(qw, tw)
                        if sim > best_sim:
                            best_sim = sim
                    token_sims.append(best_sim)
                
                min_token_threshold = 0.80 if len(q_words) <= 2 else 0.75
                if token_sims and all(ts >= min_token_threshold for ts in token_sims):
                    avg_sim = sum(token_sims) / len(token_sims)
                    if len(q_words) == len(t_words):
                        score = 88.0 + 10.0 * max(0.0, (avg_sim - 0.75) / 0.25)
                    else:
                        coverage = len(q_words) / len(t_words)
                        score = 80.0 + (12.0 * coverage * avg_sim)
                    match_type = "fuzzy"
                elif token_sims and len(q_words) >= 3 and sum(1 for ts in token_sims if ts >= 0.80) >= (len(q_words) - 1):
                    avg_sim = sum(token_sims) / len(token_sims)
                    coverage = len(q_words) / len(t_words)
                    score = 78.0 + (10.0 * coverage * avg_sim)
                    match_type = "fuzzy"

    # 4. Global string similarity fallback
    if score < 85.0 and len(q_base) >= 4 and len(t_base) >= 4:
        global_sim = SequenceMatcher(None, q_base, t_base).ratio()
        if global_sim >= 0.82:
            computed_score = 78.0 + 17.0 * max(0.0, (global_sim - 0.82) / 0.18)
            if computed_score > score:
                score = computed_score
                match_type = "fuzzy"

    # 5. Year Disambiguation
    if score >= 70.0 and extracted_q_year:
        if extracted_t_year == extracted_q_year:
            score = min(100.0, score + 15.0)
        elif extracted_t_year and extracted_t_year not in ("N/A", "None", "", "0") and extracted_t_year != extracted_q_year:
            score = max(0.0, score - 35.0)

    if score >= 75.0:
        return True, min(100.0, score), match_type
    return False, score, "rejected"


async def _get_search_candidates(collection, query: str, limit: int = 60) -> list[dict]:
    """
    Bounded, indexed candidate retrieval from MongoDB:
    1. Exact match on normalized_name or search_aliases/aliases
    2. Prefix / token regex match
    3. Fallback bounded scan (up to limit)
    Prevents event-loop blocking by avoiding full collection scans.
    """
    raw_query = str(query or "").strip()
    if not raw_query:
        return []

    q_norm = normalize_search_text(raw_query)
    clean_raw = re.sub(r"\b(?:s\d+|season\s*\d+|ep?\d+|episode\s*\d+|\d{4})\b", "", raw_query, flags=re.IGNORECASE).strip()
    clean_norm = normalize_search_text(clean_raw)

    candidates = []
    seen_ids = set()

    # 1. Exact or Alias Matches
    exact_conds = [
        {"normalized_name": q_norm},
        {"normalized_title": q_norm},
        {"search_aliases": q_norm},
        {"aliases": q_norm},
        {"generated_aliases": q_norm},
        {"title": {"$regex": f"^{re.escape(raw_query)}$", "$options": "i"}},
        {"name": {"$regex": f"^{re.escape(raw_query)}$", "$options": "i"}},
        {"second_name": {"$regex": f"^{re.escape(raw_query)}$", "$options": "i"}}
    ]
    if clean_norm and clean_norm != q_norm:
        exact_conds.extend([
            {"normalized_name": clean_norm},
            {"normalized_title": clean_norm},
            {"search_aliases": clean_norm},
            {"aliases": clean_norm},
            {"generated_aliases": clean_norm},
            {"title": {"$regex": f"^{re.escape(clean_raw)}$", "$options": "i"}},
            {"name": {"$regex": f"^{re.escape(clean_raw)}$", "$options": "i"}},
            {"second_name": {"$regex": f"^{re.escape(clean_raw)}$", "$options": "i"}}
        ])

    if " and " in f" {q_norm} ":
        no_and = re.sub(r"\s+", " ", re.sub(r"\band\b", " ", q_norm)).strip()
        if no_and and no_and != q_norm:
            exact_conds.extend([
                {"normalized_name": no_and},
                {"normalized_title": no_and},
                {"search_aliases": no_and},
                {"aliases": no_and},
                {"generated_aliases": no_and},
                {"title": {"$regex": f"^{re.escape(no_and)}$", "$options": "i"}},
                {"name": {"$regex": f"^{re.escape(no_and)}$", "$options": "i"}}
            ])

    try:
        exact_cursor = collection.find({
            "status": {"$ne": "deleted"},
            "$or": exact_conds
        }).limit(25)
        async for doc in exact_cursor:
            if doc["_id"] not in seen_ids:
                seen_ids.add(doc["_id"])
                candidates.append(doc)
    except Exception as e:
        logger.warning(f"[SEARCH CANDIDATE EXACT ERROR] {e}")

    # Short-circuit: if Step 1 already found exact normalized title/name match(es), skip slow Step 2 20-regex scan
    exact_targets = {t for t in (q_norm, clean_norm) if t}
    if candidates and any(
        str(d.get("normalized_title") or d.get("normalized_name") or "").strip().lower() in exact_targets
        for d in candidates
    ):
        return candidates

    # 2. Token / Prefix Regex Match (bounded)
    if len(candidates) < limit:
        remaining = limit - len(candidates)
        words = [w for w in q_norm.split() if len(w) >= 2 and w not in COMMON_STOPWORDS]
        if not words and q_norm:
            words = [q_norm]

        token_conds = []
        for w in words[:4]:
            token_conds.append({"title": {"$regex": re.escape(w), "$options": "i"}})
            token_conds.append({"name": {"$regex": re.escape(w), "$options": "i"}})
            token_conds.append({"normalized_name": {"$regex": re.escape(w), "$options": "i"}})
            token_conds.append({"search_aliases": {"$regex": f"^{re.escape(w)}", "$options": "i"}})
            token_conds.append({"second_name": {"$regex": re.escape(w), "$options": "i"}})

        if token_conds:
            try:
                regex_cursor = collection.find({
                    "status": {"$ne": "deleted"},
                    "_id": {"$nin": list(seen_ids)},
                    "$or": token_conds
                }).limit(remaining)
                async for doc in regex_cursor:
                    if doc["_id"] not in seen_ids:
                        seen_ids.add(doc["_id"])
                        candidates.append(doc)
            except Exception as e:
                logger.warning(f"[SEARCH CANDIDATE REGEX ERROR] {e}")

    # 3. Fallback bounded retrieval if no candidates (e.g. heavy typo on 1st word)
    if not candidates:
        try:
            fallback_cursor = collection.find({"status": {"$ne": "deleted"}}).sort("updated_at", -1).limit(40)
            async for doc in fallback_cursor:
                if doc["_id"] not in seen_ids:
                    seen_ids.add(doc["_id"])
                    candidates.append(doc)
        except Exception as e:
            logger.warning(f"[SEARCH CANDIDATE FALLBACK ERROR] {e}")

    return candidates


_SUPER_SEARCH_CACHE: dict[tuple[str, str], tuple[float, list[dict]]] = {}


async def search_series(query: str) -> list[dict]:
    """Smart fuzzy search across series names, scored and deduplicated (with 15s hot cache)."""
    raw_query = str(query or "").strip()
    if not raw_query:
        return []

    cache_k = ("series", raw_query.lower())
    now_m = time.monotonic()
    c_entry = _SUPER_SEARCH_CACHE.get(cache_k)
    if c_entry and (now_m - c_entry[0]) < 15.0:
        return c_entry[1]

    q_norm = normalize_search_text(raw_query)
    if not q_norm:
        return []

    clean_raw = re.sub(r"\b(?:s\d+|season\s*\d+|ep?\d+|episode\s*\d+|\d{4})\b", "", raw_query, flags=re.IGNORECASE).strip()

    # Retrieve bounded candidates from MongoDB
    candidates = await _get_search_candidates(series_col, raw_query, limit=60)

    if not candidates:
        logger.info(f"[SMART SEARCH] type=series query={raw_query!r} matched=False reason=no_candidates")
        return []

    scored_results = []
    for doc in candidates:
        c_name = doc.get("name") or doc.get("title") or ""
        c_year = str(doc.get("year", "")).strip()
        c_aliases = doc.get("aliases") or []
        c_gen_aliases = doc.get("generated_aliases") or []
        all_c_aliases = list(set(c_aliases + c_gen_aliases + generate_smart_aliases(c_name)))

        is_match, score, match_type = compute_smart_search_score(
            query=raw_query,
            target_title=c_name,
            aliases=all_c_aliases,
            target_year=c_year,
            query_year=None
        )

        if not is_match and clean_raw and clean_raw != raw_query:
            is_match_clean, score_clean, match_type_clean = compute_smart_search_score(
                query=clean_raw,
                target_title=c_name,
                aliases=all_c_aliases,
                target_year=c_year,
                query_year=None
            )
            if is_match_clean and score_clean > score:
                is_match, score, match_type = is_match_clean, score_clean, match_type_clean

        if is_match and score >= 75.0:
            logger.info(
                f"[SMART SEARCH] type=series query={raw_query!r} candidate={c_name!r} match_type={match_type} confidence={score:.1f}"
            )
            scored_results.append((score, doc))

    scored_results.sort(key=lambda x: -x[0])

    seen = set()
    dedup = []
    for score, doc in scored_results:
        name_lower = normalize_search_text(doc.get("name", ""))
        year = str(doc.get("year", "")).strip()
        imdb_id = str(doc.get("imdb_id", "")).strip()
        dedup_key = imdb_id if imdb_id else f"{name_lower}||{year}"
        if dedup_key not in seen:
            seen.add(dedup_key)
            dedup.append(doc)
            if len(dedup) == 10:
                break

    if len(_SUPER_SEARCH_CACHE) > 500:
        _SUPER_SEARCH_CACHE.clear()
    _SUPER_SEARCH_CACHE[("series", raw_query.lower())] = (time.monotonic(), dedup)
    return dedup


# ─── Settings / Global Thumbnail ─────────────────────────────────────────────

async def save_series_thumbnail(file_id: str):
    await settings_col.update_one(
        {"_id": "global_thumbnail"},
        {"$set": {"file_id": file_id}},
        upsert=True
    )
    try:
        from utils import temp
        temp.GLOBAL_SERIES_THUMBNAIL = file_id
        temp.GLOBAL_SERIES_THUMBNAIL_LOADED = True
    except Exception:
        pass

async def get_series_thumbnail() -> str | None:
    try:
        from utils import temp
        if getattr(temp, "GLOBAL_SERIES_THUMBNAIL_LOADED", False):
            return getattr(temp, "GLOBAL_SERIES_THUMBNAIL", None)
        if getattr(temp, "GLOBAL_SERIES_THUMBNAIL", None):
            temp.GLOBAL_SERIES_THUMBNAIL_LOADED = True
            return temp.GLOBAL_SERIES_THUMBNAIL
    except Exception:
        pass
    doc = await settings_col.find_one({"_id": "global_thumbnail"})
    fid = doc.get("file_id") if doc else None
    try:
        from utils import temp
        temp.GLOBAL_SERIES_THUMBNAIL = fid
        temp.GLOBAL_SERIES_THUMBNAIL_LOADED = True
    except Exception:
        pass
    return fid

async def delete_series_thumbnail():
    await settings_col.delete_one({"_id": "global_thumbnail"})
    try:
        from utils import temp
        temp.GLOBAL_SERIES_THUMBNAIL = None
        temp.GLOBAL_SERIES_THUMBNAIL_LOADED = True
    except Exception:
        pass


async def update_series(series_id: str, data: dict):
    """Partial update on a series document."""
    if "name" in data and data["name"]:
        clean_name = clean_series_title(data["name"])
        data["name"] = clean_name
        data["normalized_name"] = _normalize(clean_name)
        data["series_key"] = make_series_key(clean_name)
    data["updated_at"] = datetime.utcnow()
    await series_col.update_one(
        {"_id": ObjectId(series_id)},
        {"$set": data}
    )


# ─── Announcement Channel & Tracking ──────────────────────────────────────────

async def set_announcement_channel(channel_id: int | str):
    """Save or update the configured announcement channel ID."""
    cid = int(channel_id) if str(channel_id).lstrip("-").isdigit() else str(channel_id)
    await settings_col.update_one(
        {"_id": "announcement_channel"},
        {"$set": {"channel_id": cid}},
        upsert=True
    )

async def get_announcement_channel() -> int | str | None:
    """Retrieve the configured announcement channel ID."""
    doc = await settings_col.find_one({"_id": "announcement_channel"})
    cid = doc.get("channel_id") if doc else None
    if not cid:
        try:
            from info import ANNOUNCEMENT_CHANNEL
            cid = ANNOUNCEMENT_CHANNEL
        except Exception:
            from os import environ
            cid = environ.get("ANNOUNCEMENT_CHANNEL") or environ.get("ANO_CHANNEL")
    return cid

async def delete_announcement_channel():
    """Delete the configured announcement channel setting."""
    await settings_col.delete_one({"_id": "announcement_channel"})


async def set_distribution_channel(channel_id: int | str):
    """Save or update the configured distribution channel ID."""
    cid = int(channel_id) if str(channel_id).lstrip("-").isdigit() else str(channel_id)
    await settings_col.update_one(
        {"_id": "distribution_channel"},
        {"$set": {"channel_id": cid}},
        upsert=True
    )
    try:
        from utils import temp
        temp.DISTRIBUTION_CHANNEL = cid
    except Exception:
        pass


async def get_distribution_channel() -> int | str | None:
    """Retrieve the configured distribution channel ID."""
    try:
        from utils import temp
        if getattr(temp, "DISTRIBUTION_CHANNEL", None):
            return temp.DISTRIBUTION_CHANNEL
    except Exception:
        pass

    doc = await settings_col.find_one({"_id": "distribution_channel"})
    cid = doc.get("channel_id") if doc else None
    if not cid:
        try:
            from info import DISTRIBUTION_CHANNEL
            cid = DISTRIBUTION_CHANNEL
        except Exception:
            from os import environ
            cid = environ.get("DISTRIBUTION_CHANNEL") or environ.get("DIS_CHANNEL")

    if cid and str(cid).lstrip("-").isdigit():
        cid = int(cid)

    try:
        from utils import temp
        temp.DISTRIBUTION_CHANNEL = cid
    except Exception:
        pass
    return cid


async def delete_distribution_channel():
    """Delete the configured distribution channel setting."""
    await settings_col.delete_one({"_id": "distribution_channel"})
    try:
        from utils import temp
        temp.DISTRIBUTION_CHANNEL = None
    except Exception:
        pass


async def load_distribution_channel_cache():
    """Preload distribution channel into memory cache at startup."""
    try:
        await get_distribution_channel()
    except Exception as e:
        logger.warning(f"Failed to load distribution channel cache: {e}")


async def set_super_filter_enabled(enabled: bool):
    """Super Filter is permanently enabled."""
    await settings_col.update_one(
        {"_id": "super_filter_enabled"},
        {"$set": {"enabled": True}},
        upsert=True
    )
    try:
        from utils import temp
        temp.SUPER_FILTER_ENABLED = True
    except Exception:
        pass
    return True


async def is_super_filter_enabled() -> bool:
    """Super Filter is always enabled."""
    try:
        from utils import temp
        temp.SUPER_FILTER_ENABLED = True
    except Exception:
        pass
    return True


async def load_super_filter_cache():
    """Ensure super filter cache is enabled at startup."""
    try:
        await set_super_filter_enabled(True)
    except Exception as e:
        logger.warning(f"Failed to load super filter cache: {e}")


async def set_group_ephemeral_mode(enabled: bool) -> bool:
    """Save or update group ephemeral ('Only visible to you') mode in DB and cache."""
    val = bool(enabled)
    await settings_col.update_one(
        {"_id": "group_ephemeral_mode"},
        {"$set": {"enabled": val}},
        upsert=True
    )
    try:
        from utils import temp
        temp.GROUP_EPHEMERAL_MODE = val
    except Exception:
        pass
    return val


async def is_group_ephemeral_mode() -> bool:
    """Return whether Super Filter group ephemeral ('Only visible to you') mode is enabled."""
    try:
        from utils import temp
        if hasattr(temp, "GROUP_EPHEMERAL_MODE") and temp.GROUP_EPHEMERAL_MODE is not None:
            return bool(temp.GROUP_EPHEMERAL_MODE)
    except Exception:
        pass

    doc = await settings_col.find_one({"_id": "group_ephemeral_mode"})
    val = bool(doc.get("enabled", False)) if doc else False
    try:
        from utils import temp
        temp.GROUP_EPHEMERAL_MODE = val
    except Exception:
        pass
    return val


async def load_group_ephemeral_cache():
    """Preload group ephemeral mode setting into memory cache at startup."""
    try:
        await is_group_ephemeral_mode()
    except Exception as e:
        logger.warning(f"Failed to load group ephemeral cache: {e}")


async def set_group_reply_guard(enabled: bool) -> bool:
    """Persist Option 4 (block member-to-member replies in groups without muting)."""
    val = bool(enabled)
    await settings_col.update_one(
        {"_id": "group_reply_guard"},
        {"$set": {"enabled": val}},
        upsert=True
    )
    try:
        from utils import temp
        temp.GROUP_REPLY_GUARD = val
    except Exception:
        pass
    return val


async def is_group_reply_guard() -> bool:
    """Return whether member-to-member reply blocking in groups is enabled (defaults to True)."""
    try:
        from utils import temp
        if hasattr(temp, "GROUP_REPLY_GUARD") and temp.GROUP_REPLY_GUARD is not None:
            return bool(temp.GROUP_REPLY_GUARD)
    except Exception:
        pass

    doc = await settings_col.find_one({"_id": "group_reply_guard"})
    val = bool(doc.get("enabled", True)) if doc else True
    try:
        from utils import temp
        temp.GROUP_REPLY_GUARD = val
    except Exception:
        pass
    return val


async def load_group_reply_guard_cache():
    """Preload group reply guard setting into memory cache at startup."""
    try:
        await is_group_reply_guard()
    except Exception as e:
        logger.warning(f"Failed to load group reply guard cache: {e}")


CHANNEL_DELIVERY_DEFAULT_ID = -1005641380494


async def set_channel_ephemeral_delivery(enabled: bool, channel_id: int = None) -> bool:
    """Persist Channel Ephemeral Delivery Mode (send Super/Normal files to channel visible only to requester)."""
    val = bool(enabled)
    cid = int(channel_id) if channel_id is not None else await get_channel_ephemeral_delivery_id()
    await settings_col.update_one(
        {"_id": "channel_ephemeral_delivery"},
        {"$set": {"enabled": val, "channel_id": cid}},
        upsert=True
    )
    try:
        from utils import temp
        temp.CHANNEL_EPHEMERAL_DELIVERY = val
        temp.CHANNEL_EPHEMERAL_DELIVERY_ID = cid
    except Exception:
        pass
    return val


async def is_channel_ephemeral_delivery() -> bool:
    """Return whether Channel Ephemeral Delivery Mode is enabled."""
    try:
        from utils import temp
        if hasattr(temp, "CHANNEL_EPHEMERAL_DELIVERY") and temp.CHANNEL_EPHEMERAL_DELIVERY is not None:
            return bool(temp.CHANNEL_EPHEMERAL_DELIVERY)
    except Exception:
        pass

    doc = await settings_col.find_one({"_id": "channel_ephemeral_delivery"})
    val = bool(doc.get("enabled", False)) if doc else False
    cid = int(doc.get("channel_id", CHANNEL_DELIVERY_DEFAULT_ID)) if doc else CHANNEL_DELIVERY_DEFAULT_ID
    try:
        from utils import temp
        temp.CHANNEL_EPHEMERAL_DELIVERY = val
        temp.CHANNEL_EPHEMERAL_DELIVERY_ID = cid
    except Exception:
        pass
    return val


async def get_channel_ephemeral_delivery_id() -> int:
    """Return the target channel ID for Channel Ephemeral Delivery (defaults to -1005641380494)."""
    try:
        from utils import temp
        if hasattr(temp, "CHANNEL_EPHEMERAL_DELIVERY_ID") and temp.CHANNEL_EPHEMERAL_DELIVERY_ID:
            return int(temp.CHANNEL_EPHEMERAL_DELIVERY_ID)
    except Exception:
        pass

    doc = await settings_col.find_one({"_id": "channel_ephemeral_delivery"})
    cid = int(doc.get("channel_id", CHANNEL_DELIVERY_DEFAULT_ID)) if doc else CHANNEL_DELIVERY_DEFAULT_ID
    try:
        from utils import temp
        temp.CHANNEL_EPHEMERAL_DELIVERY_ID = cid
    except Exception:
        pass
    return cid


async def load_channel_ephemeral_delivery_cache():
    """Preload channel ephemeral delivery setting into memory cache at startup."""
    try:
        await is_channel_ephemeral_delivery()
    except Exception as e:
        logger.warning(f"Failed to load channel ephemeral delivery cache: {e}")

async def is_announcement_sent(announcement_key: str, filter_type: str = None, filter_id: str = None) -> bool:
    """Check if an announcement has already been sent for a series or movie."""
    key = str(announcement_key).strip()
    f_id = str(filter_id).strip() if filter_id else ""
    f_type = str(filter_type).strip().lower() if filter_type else ""

    if not f_type:
        if key.startswith("series:"):
            f_type = "series"
            f_id = key.split(":", 1)[1]
        elif key.startswith("movie:"):
            f_type = "movie"
            f_id = key.split(":", 1)[1]
        else:
            f_id = key

    # 1. Check announcements collection by announcement_key or legacy series_id
    query_conditions = [
        {"announcement_key": key, "sent": True},
        {"announcement_key": key}
    ]
    if f_id:
        query_conditions.extend([
            {"series_id": f_id, "sent": True},
            {"series_id": f_id},
            {"filter_id": f_id, "sent": True},
            {"filter_id": f_id}
        ])
    existing = await announcements_col.find_one({"$or": query_conditions})
    if existing:
        return True

    # 2. Check series_col or super_movies_col document flag
    if f_type in ("series", "") and f_id:
        try:
            sdoc = await series_col.find_one({"_id": ObjectId(f_id)})
            if sdoc and sdoc.get("announcement_sent"):
                return True
        except Exception:
            pass

    if f_type in ("movie", "") and f_id:
        try:
            mdoc = await super_movies_col.find_one({"_id": ObjectId(f_id)})
            if mdoc and mdoc.get("announcement_sent"):
                return True
        except Exception:
            pass

    return False

async def get_announcement(identifier: str, filter_type: str = None) -> dict | None:
    """Fetch the persistent announcement record for a series or movie."""
    raw = str(identifier).strip()
    return await announcements_col.find_one({
        "$or": [
            {"announcement_key": raw},
            {"series_id": raw},
            {"filter_id": raw}
        ]
    })

async def save_announcement(filter_id: str, channel_id: int | str, message_id: int, filter_type: str = "series", series_key: str = "") -> str:
    """Save an announcement tracking record."""
    fid = str(filter_id).strip()
    ftype = str(filter_type).strip().lower() if filter_type else ("movie" if fid.startswith("movie:") else "series")

    if fid.startswith(f"{ftype}:"):
        actual_id = fid.split(":", 1)[1]
        announcement_key = fid
    else:
        actual_id = fid
        announcement_key = f"{ftype}:{actual_id}"

    doc = {
        "announcement_key": announcement_key,
        "filter_type": ftype,
        "filter_id": actual_id,
        "series_id": actual_id,  # backward compatibility
        "channel_id": channel_id,
        "message_id": message_id,
        "series_key": series_key,
        "sent": True,
        "sent_at": datetime.utcnow()
    }
    try:
        await announcements_col.update_one(
            {"$or": [{"announcement_key": announcement_key}, {"series_id": actual_id}]},
            {"$set": doc},
            upsert=True
        )
    except Exception:
        # Handle unique index collisions on series_id / announcement_key across legacy docs
        try:
            res = await announcements_col.update_one(
                {"series_id": actual_id},
                {"$set": doc}
            )
            if res.matched_count == 0:
                await announcements_col.update_one(
                    {"announcement_key": announcement_key},
                    {"$set": doc},
                    upsert=True
                )
        except Exception as e:
            logger.warning(f"[SAVE ANNOUNCEMENT FALLBACK ERROR] {announcement_key}: {e}")
    if ftype == "series":
        try:
            await series_col.update_one(
                {"_id": ObjectId(actual_id)},
                {"$set": {"announcement_sent": True, "announcement_message_id": message_id}}
            )
        except Exception:
            pass
    elif ftype == "movie":
        try:
            await super_movies_col.update_one(
                {"_id": ObjectId(actual_id)},
                {"$set": {"announcement_sent": True, "announcement_message_id": message_id}}
            )
        except Exception:
            pass
    return actual_id

async def delete_announcement(identifier: str, filter_type: str = None) -> dict | None:
    """
    Delete an announcement record for a series and clear its tracking flag.
    Returns the deleted announcement record if it existed.
    """
    raw = str(identifier).strip()
    doc = await announcements_col.find_one({
        "$or": [
            {"announcement_key": raw},
            {"series_id": raw},
            {"filter_id": raw}
        ]
    })
    if doc:
        await announcements_col.delete_many({
            "$or": [
                {"announcement_key": doc.get("announcement_key") or raw},
                {"series_id": doc.get("series_id") or raw},
                {"filter_id": doc.get("filter_id") or raw}
            ]
        })
        actual_id = doc.get("filter_id") or doc.get("series_id") or raw
        ftype = doc.get("filter_type") or ("movie" if "movie:" in raw else "series")
        if ftype == "series":
            try:
                await series_col.update_one(
                    {"_id": ObjectId(actual_id)},
                    {"$unset": {"announcement_sent": "", "announcement_message_id": ""}}
                )
            except Exception:
                pass
        elif ftype == "movie":
            try:
                await super_movies_col.update_one(
                    {"_id": ObjectId(actual_id)},
                    {"$unset": {"announcement_sent": "", "announcement_message_id": ""}}
                )
            except Exception:
                pass


async def schedule_delayed_filter_announcement(filter_type: str, filter_id: str, delay: int = 5):
    """
    Schedules an announcement with a debounce timer (default 5 seconds).
    If more files or episodes arrive within the window, the timer waits until quiet before dispatching.
    Then dispatches the announcement with the divider sticker to the announcement channel.
    """
    import time
    from utils import temp
    if not hasattr(temp, "PENDING_ANNOUNCEMENTS"):
        temp.PENDING_ANNOUNCEMENTS = {}

    key = f"{filter_type}:{filter_id}"
    now = time.time()

    if key in temp.PENDING_ANNOUNCEMENTS:
        existing_task = temp.PENDING_ANNOUNCEMENTS[key].get("task")
        if existing_task and not existing_task.done():
            temp.PENDING_ANNOUNCEMENTS[key]["last_file_time"] = now
            prev_delay = temp.PENDING_ANNOUNCEMENTS[key].get("delay", delay)
            if delay < prev_delay:
                temp.PENDING_ANNOUNCEMENTS[key]["delay"] = delay
            logger.info(f"[ANNOUNCEMENT DEBOUNCE] Updated last_file_time for {key} (delay={temp.PENDING_ANNOUNCEMENTS[key]['delay']}s)")
            return
        temp.PENDING_ANNOUNCEMENTS.pop(key, None)

    temp.PENDING_ANNOUNCEMENTS[key] = {
        "last_file_time": now,
        "filter_type": filter_type,
        "filter_id": filter_id,
        "delay": delay
    }

    async def _debounce_worker():
        logger.info(f"[ANNOUNCEMENT DEBOUNCE START] Waiting {delay}s for {key}")
        try:
            await asyncio.sleep(delay)
            while True:
                entry = temp.PENDING_ANNOUNCEMENTS.get(key)
                if not entry:
                    return
                elapsed = time.time() - entry["last_file_time"]
                target_delay = entry.get("delay", delay)
                if elapsed < target_delay:
                    await asyncio.sleep(target_delay - elapsed)
                else:
                    break

            temp.PENDING_ANNOUNCEMENTS.pop(key, None)

            # Check if channel is configured
            cid = await get_announcement_channel()
            if not cid:
                logger.info(f"[ANNOUNCEMENT DEBOUNCE CANCELLED] Channel not configured for {key}")
                return

            # Check if already sent
            if await is_announcement_sent(key, filter_type=filter_type, filter_id=str(filter_id)):
                logger.info(f"[ANNOUNCEMENT DEBOUNCE SKIP] Already sent for {key}")
                return

            # Dispatch announcement (prefer active Delivery Bot, matching normal announcement worker)
            from utils import get_active_delivery_bot
            deliv_bot = get_active_delivery_bot() or getattr(temp, "BOT", None)
            from plugins.series import announce_filter_created
            sent_ok = await announce_filter_created(client=deliv_bot, filter_type=filter_type, filter_id=str(filter_id), force=True)
            if sent_ok:
                logger.info(f"[ANNOUNCEMENT DEBOUNCE DISPATCHED] Successfully announced {key}")
            else:
                logger.warning(f"[ANNOUNCEMENT DEBOUNCE FAILED] Failed to announce {key}")
        except Exception as e:
            logger.error(f"[ANNOUNCEMENT DEBOUNCE ERROR] {key}: {e}", exc_info=True)
        finally:
            temp.PENDING_ANNOUNCEMENTS.pop(key, None)

    task = asyncio.create_task(_debounce_worker())
    temp.PENDING_ANNOUNCEMENTS[key]["task"] = task


async def schedule_delayed_normal_announcement(title: str, year: str = "N/A", delay: int = 60):
    """
    Schedules an announcement for a Normal Filter movie/series with a 60-second debounce delay.
    Waits 60 seconds after the last file is added before dispatching the announcement with divider sticker.
    """
    import time
    from utils import temp
    if not hasattr(temp, "PENDING_ANNOUNCEMENTS"):
        temp.PENDING_ANNOUNCEMENTS = {}

    clean_t = str(title).strip()
    clean_y = str(year).strip() if year and str(year).upper() != "N/A" else "N/A"
    norm_slug = f"{clean_t.lower()}_{clean_y}"
    key = f"normal:{norm_slug}"
    now = time.time()

    if key in temp.PENDING_ANNOUNCEMENTS:
        temp.PENDING_ANNOUNCEMENTS[key]["last_file_time"] = now
        logger.info(f"[NORMAL ANNOUNCEMENT DEBOUNCE] Updated last_file_time for {key}")
        return

    temp.PENDING_ANNOUNCEMENTS[key] = {
        "last_file_time": now,
        "title": clean_t,
        "year": clean_y,
        "delay": delay
    }

    async def _normal_debounce_worker():
        logger.info(f"[NORMAL ANNOUNCEMENT DEBOUNCE START] Waiting {delay}s for {key}")
        try:
            await asyncio.sleep(delay)
            while True:
                entry = temp.PENDING_ANNOUNCEMENTS.get(key)
                if not entry:
                    return
                elapsed = time.time() - entry["last_file_time"]
                target_delay = entry.get("delay", delay)
                if elapsed < target_delay:
                    await asyncio.sleep(target_delay - elapsed)
                else:
                    break

            temp.PENDING_ANNOUNCEMENTS.pop(key, None)

            # Check announcement channel
            cid = await get_announcement_channel()
            if not cid:
                logger.info(f"[NORMAL ANNOUNCEMENT DEBOUNCE CANCELLED] Channel not configured for {key}")
                return

            # Check if already sent
            if await is_announcement_sent(key, filter_type="normal", filter_id=norm_slug):
                logger.info(f"[NORMAL ANNOUNCEMENT DEBOUNCE SKIP] Already sent for {key}")
                return

            from plugins.pm_filter import dispatch_normal_filter_announcement
            from utils import get_active_delivery_bot
            deliv_bot = get_active_delivery_bot() or getattr(temp, "BOT", None)
            await dispatch_normal_filter_announcement(client=deliv_bot, title=clean_t, year=clean_y, channel_id=cid)
            logger.info(f"[NORMAL ANNOUNCEMENT DEBOUNCE DISPATCHED] Successfully announced {key}")
        except Exception as e:
            logger.error(f"[NORMAL ANNOUNCEMENT DEBOUNCE ERROR] {key}: {e}", exc_info=True)
        finally:
            temp.PENDING_ANNOUNCEMENTS.pop(key, None)

    task = asyncio.create_task(_normal_debounce_worker())
    temp.PENDING_ANNOUNCEMENTS[key]["task"] = task


async def schedule_delayed_normal_announcement_for_file(file_doc: dict, delay: int = 60):
    """
    Parses title and year from a new file document and schedules a delayed Normal Filter announcement.
    """
    if not file_doc:
        return
    fname = file_doc.get("file_name", "")
    if not fname:
        return
    from utils import clean_file_name, strip_file_prefix_markers
    cleaned = strip_file_prefix_markers(fname)
    # Extract year if present
    year_match = re.search(r"(?i)(?<!\d)(19\d\d|20\d\d)(?!\d)", cleaned)
    year = year_match.group(1) if year_match else "N/A"

    if year_match:
        raw_title = cleaned[:year_match.start()]
    else:
        raw_title = re.sub(r"(?i)\.(mkv|mp4|avi|mov|flv|wmv|webm)$", "", cleaned)
        raw_title = re.sub(r"(?i)[\s._\-\(\[]*(480p|720p|1080p|2160p|4k|hdrip|bluray|web-dl|webrip|dvdrip|hevc|x264|x265)[\s._\-\)\]]*.*$", "", raw_title)

    title = re.sub(r"[\s._\-+]+", " ", raw_title).strip()
    if len(title) < 2:
        return

    await schedule_delayed_normal_announcement(title=title, year=year, delay=delay)
# ─── Super Filter Custom Emoji Settings ───────────────────────────────────────

async def set_super_button_emoji(button_type: str, custom_emoji_id: str, fallback_emoji: str) -> bool:
    """
    Saves custom emoji settings for a button type ('lang', 'season', 'quality') in MongoDB.
    """
    b_type = str(button_type).lower().strip()
    if b_type in ("l", "lang", "language"):
        doc_id = "emoji_setting_lang"
        cache_key = "lang"
    elif b_type in ("s", "season", "seasons"):
        doc_id = "emoji_setting_season"
        cache_key = "season"
    elif b_type in ("q", "qual", "quality", "qualities"):
        doc_id = "emoji_setting_quality"
        cache_key = "quality"
    else:
        return False

    data = {
        "custom_emoji_id": str(custom_emoji_id).strip(),
        "fallback_emoji": str(fallback_emoji).strip(),
        "updated_at": datetime.utcnow()
    }
    await settings_col.update_one(
        {"_id": doc_id},
        {"$set": data},
        upsert=True
    )
    # Update in-memory cache in temp
    try:
        from utils import temp
        if not hasattr(temp, "SUPER_BUTTON_EMOJIS") or not isinstance(temp.SUPER_BUTTON_EMOJIS, dict):
            temp.SUPER_BUTTON_EMOJIS = {}
        temp.SUPER_BUTTON_EMOJIS[cache_key] = data
    except Exception:
        pass
    return True


async def get_super_button_emoji(button_type: str) -> dict | None:
    """
    Retrieves custom emoji settings for a button type ('lang', 'season', 'quality').
    """
    b_type = str(button_type).lower().strip()
    if b_type in ("l", "lang", "language"):
        doc_id = "emoji_setting_lang"
        cache_key = "lang"
    elif b_type in ("s", "season", "seasons"):
        doc_id = "emoji_setting_season"
        cache_key = "season"
    elif b_type in ("q", "qual", "quality", "qualities"):
        doc_id = "emoji_setting_quality"
        cache_key = "quality"
    else:
        return None

    try:
        from utils import temp
        if hasattr(temp, "SUPER_BUTTON_EMOJIS") and isinstance(temp.SUPER_BUTTON_EMOJIS, dict) and cache_key in temp.SUPER_BUTTON_EMOJIS:
            return temp.SUPER_BUTTON_EMOJIS.get(cache_key)
    except Exception:
        pass

    doc = await settings_col.find_one({"_id": doc_id})
    if doc:
        res = {
            "custom_emoji_id": doc.get("custom_emoji_id", ""),
            "fallback_emoji": doc.get("fallback_emoji", "")
        }
    else:
        res = None

    try:
        from utils import temp
        if not hasattr(temp, "SUPER_BUTTON_EMOJIS") or not isinstance(temp.SUPER_BUTTON_EMOJIS, dict):
            temp.SUPER_BUTTON_EMOJIS = {}
        temp.SUPER_BUTTON_EMOJIS[cache_key] = res
    except Exception:
        pass

    return res


async def get_all_super_button_emojis() -> dict:
    """
    Retrieves all custom emoji settings for language, season, and quality buttons.
    """
    res = {}
    for k in ("lang", "season", "quality"):
        res[k] = await get_super_button_emoji(k)
    return res


async def delete_all_super_button_emojis() -> int:
    """
    Deletes all saved custom emoji settings for language, season, and quality buttons.
    """
    result = await settings_col.delete_many({
        "_id": {"$in": ["emoji_setting_lang", "emoji_setting_season", "emoji_setting_quality"]}
    })
    try:
        from utils import temp
        temp.SUPER_BUTTON_EMOJIS = {
            "lang": None,
            "season": None,
            "quality": None
        }
    except Exception:
        pass
    return result.deleted_count


async def load_super_button_emojis_cache():
    """
    Preloads saved emoji settings from MongoDB into temp.SUPER_BUTTON_EMOJIS.
    """
    try:
        from utils import temp
        if not hasattr(temp, "SUPER_BUTTON_EMOJIS") or not isinstance(temp.SUPER_BUTTON_EMOJIS, dict):
            temp.SUPER_BUTTON_EMOJIS = {}
        for doc_id, cache_key in [
            ("emoji_setting_lang", "lang"),
            ("emoji_setting_season", "season"),
            ("emoji_setting_quality", "quality")
        ]:
            doc = await settings_col.find_one({"_id": doc_id})
            if doc:
                temp.SUPER_BUTTON_EMOJIS[cache_key] = {
                    "custom_emoji_id": doc.get("custom_emoji_id", ""),
                    "fallback_emoji": doc.get("fallback_emoji", "")
                }
            else:
                temp.SUPER_BUTTON_EMOJIS[cache_key] = None
        logger.info(f"[EMOJI CACHE LOADED] {temp.SUPER_BUTTON_EMOJIS}")
    except Exception as e:
        logger.warning(f"[EMOJI CACHE LOAD FAILED] {e}")


async def set_sbatch_msgid(doc_id: str, message_id: int):
    """Set the forwarded batch message_id on an existing sbatch doc."""
    await sbatch_col.update_one(
        {"_id": ObjectId(doc_id)},
        {"$set": {"message_id": message_id}}
    )


# ─── Temp Requests (Group -> PM Flow) ─────────────────────────────────────────

async def save_temp_request(req_id: str, data: dict):
    """Save or update a temporary request (e.g. for series quality navigation or normal filter)."""
    data["_id"] = req_id
    if "created_at" not in data:
        data["created_at"] = datetime.utcnow()
    try:
        await temp_reqs_col.update_one({"_id": req_id}, {"$set": data}, upsert=True)
    except Exception as e:
        logger.warning(f"[SAVE TEMP REQUEST ERROR] req_id={req_id}: {e}")
        
async def get_temp_request(req_id: str) -> dict:
    """Retrieve a temporary request."""
    doc = await temp_reqs_col.find_one({"_id": req_id})
    if not doc and isinstance(req_id, str):
        if not req_id.startswith("n_"):
            doc = await temp_reqs_col.find_one({"_id": f"n_{req_id}"})
        elif req_id.startswith("n_"):
            doc = await temp_reqs_col.find_one({"_id": req_id[2:]})
    return doc


async def delete_series(series_id: str) -> bool:
    """
    Completely and permanently delete series, its files, batches, and announcement records from the database.
    """
    try:
        raw_id = str(series_id or "").strip()
        if not raw_id:
            return False
        q_or = []
        if ObjectId.is_valid(raw_id):
            q_or.append({"_id": ObjectId(raw_id)})
        q_or.extend([{"_id": raw_id}, {"series_key": raw_id}, {"normalized_name": raw_id}])
        await series_col.delete_many({"$or": q_or})

        # 2. Delete all files from sfiles_col
        await sfiles_col.delete_many({"series_id": _sid_query(raw_id)})

        # 3. Delete all batches from sbatch_col
        await sbatch_col.delete_many({"series_id": _sid_query(raw_id)})

        # 4. Delete all announcement records from announcements_col
        await announcements_col.delete_many({
            "$or": [
                {"series_id": raw_id},
                {"filter_id": raw_id},
                {"content_id": raw_id},
                {"announcement_key": f"series:{raw_id}"},
                {"announcement_key": raw_id},
                {"ann_key": f"series:{raw_id}"},
                {"ann_key": raw_id}
            ]
        })
        return True
    except Exception as e:
        logger.error(f"[DELETE SERIES ERROR] series_id={series_id}: {e}")
        return False


async def delete_series_filter(series_id: str) -> bool:
    """
    Canonical helper: Permanently delete the series filter and all related files from the database.
    """
    return await delete_series(series_id)



async def list_all_series() -> list[dict]:
    """Return all active series (for admin listing)."""
    cursor = series_col.find({"status": "active"}).sort("name", 1)
    return [doc async for doc in cursor]


# ─── Series Files ─────────────────────────────────────────────────────────────

async def add_series_file(data: dict) -> tuple[bool, str]:
    """
    Add one episode file.
    data keys: series_id, language, season (int), episode (int),
               quality, chat_id, message_id, file_id, file_name, file_size
    Returns (True, 'inserted') or (False, 'duplicate').
    """
    ep = int(data["episode"]) if data.get("episode") is not None else -1
    query = {
        "series_id": str(data["series_id"]),
        "language":  data["language"],
        "season":    int(data["season"]),
        "episode":   ep,
        "quality":   data["quality"],
    }
    if ep == -1 and data.get("message_id"):
        query["message_id"] = data["message_id"]

    existing = await sfiles_col.find_one(query)
    if existing:
        return False, "duplicate"

    doc = {
        "series_id":  str(data["series_id"]),
        "language":   data["language"],
        "season":     int(data["season"]),
        "episode":    ep,
        "quality":    data["quality"],
        "chat_id":    data.get("chat_id"),
        "message_id": data.get("message_id"),
        "file_id":    data.get("file_id", ""),
        "file_name":  data.get("file_name", ""),
        "file_size":  data.get("file_size", 0),
        "is_batch":   data.get("is_batch", False),
        "total_episodes": data.get("total_episodes", 1),
        "created_at": datetime.utcnow(),
    }
    try:
        await sfiles_col.insert_one(doc)
        # Check if series was Coming Soon and auto-activate it
        try:
            sid_str = str(data["series_id"]).strip()
            if len(sid_str) == 24:
                s_doc = await series_col.find_one({"_id": ObjectId(sid_str)})
                if is_filter_coming_soon(s_doc):
                    await series_col.update_one(
                        {"_id": ObjectId(sid_str)},
                        {"$set": {"coming_soon": False, "status": "active", "updated_at": datetime.utcnow()}}
                    )
                    logger.info(
                        f"[COMING SOON ACTIVATED]\n"
                        f"type=series\n"
                        f"filter_id={sid_str}\n"
                        f"status=active"
                    )
        except Exception as act_err:
            logger.warning(f"[COMING SOON AUTO-ACTIVATE ERROR] {act_err}")
        return True, "inserted"
    except DuplicateKeyError:
        return False, "duplicate"
    except Exception as e:
        logger.error(f"add_series_file error: {e}")
        return False, "error"


def _sid_query(series_id: str):
    sid = str(series_id).strip()
    candidates = [sid]
    if len(sid) == 24:
        candidates.append(sid[-8:])
        try:
            from bson import ObjectId
            candidates.append(ObjectId(sid))
        except Exception:
            pass
    elif len(sid) == 8:
        try:
            from plugins.series import _SERIES_ID_MAP
            full = _SERIES_ID_MAP.get(sid)
            if full:
                candidates.append(full)
                try:
                    from bson import ObjectId
                    candidates.append(ObjectId(full))
                except Exception:
                    pass
        except Exception:
            pass
    return {"$in": candidates} if len(candidates) > 1 else sid


def _num_query(val):
    try:
        n = int(val)
        return {"$in": [n, str(n), f"{n:02d}", f"S{n:02d}", f"s{n:02d}", f"S{n}", f"s{n}", f"Season {n}"]}
    except Exception:
        return val


async def check_episode_exists(
    series_id: str, language: str, season: int, episode: int, quality: str
) -> bool:
    """Check if a specific episode exists for given series context."""
    doc = await sfiles_col.find_one({
        "series_id": _sid_query(series_id),
        "language":  language,
        "season":    _num_query(season),
        "episode":   _num_query(episode),
        "quality":   quality,
    })
    return doc is not None


async def replace_series_file(data: dict):
    """Replace an existing episode file document."""
    ep = int(data["episode"]) if data.get("episode") is not None else -1
    del_query = {
        "series_id": _sid_query(data["series_id"]),
        "language":  data["language"],
        "season":    _num_query(data["season"]),
        "episode":   _num_query(ep),
        "quality":   data["quality"],
    }
    if ep == -1 and data.get("message_id"):
        del_query["message_id"] = data["message_id"]
    await sfiles_col.delete_many(del_query)
    await add_series_file(data)


async def get_series_files(
    series_id: str,
    language: str,
    season: int,
    episode: int,
    quality: str,
) -> list[dict]:
    """Fetch all files matching (series, lang, season, episode, quality)."""
    cursor = sfiles_col.find({
        "series_id": _sid_query(series_id),
        "language":  language,
        "season":    _num_query(season),
        "episode":   _num_query(episode),
        "quality":   quality,
    })
    return [doc async for doc in cursor]


async def find_saved_series_file(
    series_id: str,
    language: str,
    season: int,
    quality: str,
    file_id: str,
    episode: int | None = None
) -> dict | None:
    """Find an existing saved series file record in sfiles_col matching context and file_id."""
    query = {
        "series_id": _sid_query(series_id),
        "language":  language,
        "season":    _num_query(season),
        "quality":   quality,
        "file_id":   str(file_id),
        "is_batch":  {"$ne": True}
    }
    if episode is not None and (isinstance(episode, int) or (isinstance(episode, str) and str(episode).isdigit())) and int(episode) > 0:
        doc = await sfiles_col.find_one({**query, "episode": int(episode)})
        if doc:
            return doc
    return await sfiles_col.find_one(query)


async def list_series_languages(series_id: str) -> list[str]:
    """Distinct languages with at least one file saved."""
    vals = await sfiles_col.distinct("language", {"series_id": _sid_query(series_id)})
    return [v for v in vals if v]


async def list_series_seasons(series_id: str, language: str = None) -> list[int]:
    """Distinct season numbers for (series, language)."""
    import re
    q = {"series_id": _sid_query(series_id)}
    if language:
        q["language"] = {"$regex": f"^{re.escape(str(language))}$", "$options": "i"}
    vals = await sfiles_col.distinct("season", q)
    if not vals and language:
        vals = await sfiles_col.distinct("season", {"series_id": _sid_query(series_id)})
    result = []
    for v in vals:
        try:
            result.append(int(v))
        except (ValueError, TypeError):
            pass
    return sorted(list(set(result)))


async def list_season_qualities(series_id: str, language: str = None, season: int = 1) -> list[str]:
    """Distinct qualities for (series, language, season)."""
    import re
    q = {
        "series_id": _sid_query(series_id),
        "season":    _num_query(season),
    }
    if language:
        q["language"] = {"$regex": f"^{re.escape(str(language))}$", "$options": "i"}
    vals = await sfiles_col.distinct("quality", q)
    if not vals and language:
        vals = await sfiles_col.distinct("quality", {
            "series_id": _sid_query(series_id),
            "season":    _num_query(season),
        })
    return [v for v in vals if v]


async def list_quality_episodes(
    series_id: str, language: str, season: int, quality: str
) -> list[int]:
    """Distinct episodes for (series, language, season, quality) sorted strictly numerically."""
    vals = await sfiles_col.distinct(
        "episode",
        {
            "series_id": _sid_query(series_id),
            "language":  language,
            "season":    int(season),
            "quality":   quality,
        }
    )
    pos_vals = sorted(list(set(
        int(v) for v in vals 
        if (isinstance(v, int) or (isinstance(v, str) and v.isdigit())) and int(v) > 0
    )))
    neg_vals = sorted(list(set(
        int(v) for v in vals 
        if (isinstance(v, int) or (isinstance(v, str) and v.lstrip("-").isdigit())) and int(v) <= 0
    )))
    return pos_vals + neg_vals


# ─── Batch Records ────────────────────────────────────────────────────────────

async def save_batch(data: dict) -> str:
    """
    Save a batch record.
    data keys: series_id, language, season, quality,
               chat_id, first_message_id, last_message_id, total_files
    Returns inserted _id string.
    """
    doc = {
        "series_id":       data["series_id"],
        "language":        data["language"],
        "season":          int(data["season"]),
        "quality":         data["quality"],
        "chat_id":         data.get("chat_id"),
        "first_message_id": data.get("first_message_id"),
        "last_message_id":  data.get("last_message_id"),
        "total_files":     data.get("total_files", 0),
        "created_at":      datetime.utcnow(),
    }
    result = await sbatch_col.insert_one(doc)
    return str(result.inserted_id)


async def get_batches(series_id: str, language: str, season: int, quality: str) -> list[dict]:
    cursor = sbatch_col.find({
        "series_id": series_id,
        "language":  language,
        "season":    int(season),
        "quality":   quality,
    })
    return [doc async for doc in cursor]


# ─── Super Movie CRUD ────────────────────────────────────────────────────────
async def create_super_movie(data: dict) -> str:
    clean_name = clean_series_title(data.get("title", ""))
    file_ids = [str(fid) for fid in data.get("file_ids", []) if fid]
    # Deduplicate file_ids preserving order
    unique_file_ids = list(dict.fromkeys(file_ids))
    
    is_cs = bool(data.get("coming_soon", False) or data.get("status") == "coming_soon")
    status = "coming_soon" if is_cs else "active"

    gen_aliases = generate_smart_aliases(clean_name)
    user_aliases = [normalize_search_text(a) for a in data.get("aliases", []) if a]
    search_aliases = list(dict.fromkeys(user_aliases + gen_aliases))

    doc = {
        "title": clean_name,
        "normalized_name": _normalize(clean_name),
        "year": str(data.get("year", "N/A")),
        "genre": data.get("genre", "N/A"),
        "rating": str(data.get("rating", "")),
        "poster": data.get("poster", ""),
        "posters": data.get("posters") or ([data.get("poster")] if data.get("poster") else []),
        "imdb_id": data.get("imdb_id", ""),
        "tmdb_id": data.get("tmdb_id", ""),
        "original_language": data.get("original_language", ""),
        "languages": data.get("languages", []),
        "qualities": data.get("qualities", []),
        "file_ids": unique_file_ids,
        "file_associations": data.get("file_associations") or data.get("file_map") or {},
        "file_map": data.get("file_map") or data.get("file_associations") or {},
        "aliases": user_aliases,
        "generated_aliases": gen_aliases,
        "search_aliases": search_aliases,
        "created_by": data.get("created_by"),
        "announcement_sent": False,
        "coming_soon": is_cs,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "status": status,
    }
    existing = None
    if doc.get("imdb_id"):
        existing = await super_movies_col.find_one({"imdb_id": doc["imdb_id"], "status": {"$ne": "deleted"}})
    if not existing:
        existing = await super_movies_col.find_one({"normalized_name": doc["normalized_name"], "year": doc["year"], "status": {"$ne": "deleted"}})
    if not existing and doc["year"] == "N/A":
        existing = await super_movies_col.find_one({"normalized_name": doc["normalized_name"], "status": {"$ne": "deleted"}})
    if existing:
        merged_file_ids = list(dict.fromkeys((existing.get("file_ids") or []) + unique_file_ids))
        merged_langs = list(dict.fromkeys((existing.get("languages") or []) + (doc.get("languages") or [])))
        merged_quals = list(dict.fromkeys((existing.get("qualities") or []) + (doc.get("qualities") or [])))
        merged_posters = list(dict.fromkeys((existing.get("posters") or []) + (doc.get("posters") or [])))
        merged_user_aliases = list(dict.fromkeys((existing.get("aliases") or []) + user_aliases))
        merged_gen_aliases = list(dict.fromkeys(generate_smart_aliases(doc["title"] or existing.get("title"))))
        
        merged_associations = dict(existing.get("file_associations") or existing.get("file_map") or {})
        new_associations = data.get("file_associations") or data.get("file_map") or {}
        if isinstance(new_associations, dict):
            merged_associations.update(new_associations)
        
        was_cs = is_filter_coming_soon(existing)
        new_status = "active" if merged_file_ids else (doc.get("status") or existing.get("status", "active"))
        new_cs = False if merged_file_ids else (is_cs if "coming_soon" in data else existing.get("coming_soon", False))
        
        if was_cs and merged_file_ids:
            logger.info(
                f"[COMING SOON ACTIVATED]\n"
                f"type=movie\n"
                f"filter_id={existing['_id']}\n"
                f"status=active"
            )

        update_fields = {
            "title": doc["title"] or existing.get("title"),
            "year": doc["year"] if doc["year"] != "N/A" else existing.get("year", "N/A"),
            "genre": doc["genre"] if doc["genre"] != "N/A" else existing.get("genre", "N/A"),
            "rating": doc["rating"] or existing.get("rating", ""),
            "poster": doc["poster"] or existing.get("poster", ""),
            "posters": merged_posters if merged_posters else (doc.get("posters") or existing.get("posters") or []),
            "imdb_id": doc["imdb_id"] or existing.get("imdb_id", ""),
            "tmdb_id": doc.get("tmdb_id") or existing.get("tmdb_id", ""),
            "original_language": doc.get("original_language") or existing.get("original_language", ""),
            "languages": merged_langs,
            "qualities": merged_quals,
            "file_ids": merged_file_ids,
            "file_associations": merged_associations,
            "file_map": merged_associations,
            "aliases": merged_user_aliases,
            "generated_aliases": merged_gen_aliases,
            "search_aliases": list(dict.fromkeys(merged_user_aliases + merged_gen_aliases)),
            "coming_soon": new_cs,
            "status": new_status,
            "updated_at": datetime.utcnow(),
        }
        await super_movies_col.update_one({"_id": existing["_id"]}, {"$set": update_fields})
        invalidate_active_filters_cache()
        return str(existing["_id"])
    result = await super_movies_col.insert_one(doc)
    invalidate_active_filters_cache()
    return str(result.inserted_id)


async def get_super_movie(movie_id: str) -> dict | None:
    """Fetch a Super Movie by its string _id."""
    try:
        raw_id = str(movie_id or "").strip()
        if not raw_id:
            return None
        if ObjectId.is_valid(raw_id):
            doc = await super_movies_col.find_one({"_id": ObjectId(raw_id)})
        else:
            doc = await super_movies_col.find_one({"_id": raw_id})
        if doc and doc.get("status") == "deleted":
            return None
        return doc
    except Exception:
        return None


async def backfill_super_movie_normalized_names() -> int:
    """
    Backfill and normalize stored normalized_name across all existing Super Movie filters.
    Safe, idempotent, preserves all existing data.
    """
    cursor = super_movies_col.find({"status": {"$ne": "deleted"}})
    updated = 0
    async for doc in cursor:
        title = doc.get("title") or doc.get("name") or ""
        if not title:
            continue
        normalized = normalize_search_text(title)
        if not normalized:
            continue
        if doc.get("normalized_name") != normalized:
            await super_movies_col.update_one(
                {"_id": doc["_id"]},
                {"$set": {"normalized_name": normalized, "updated_at": datetime.utcnow()}}
            )
            updated += 1
    logger.info(f"[SUPER MOVIE NORMALIZATION MIGRATION] updated={updated}")
    return updated


async def search_super_movies(query: str) -> list[dict]:
    """Smart fuzzy and alias search across Super Movie records (with 15s hot cache)."""
    raw_query = str(query or "").strip()
    if not raw_query:
        return []

    cache_k = ("movie", raw_query.lower())
    now_m = time.monotonic()
    c_entry = _SUPER_SEARCH_CACHE.get(cache_k)
    if c_entry and (now_m - c_entry[0]) < 15.0:
        return c_entry[1]

    q_norm = normalize_search_text(raw_query)
    if not q_norm:
        return []

    # Optional year extraction from user query
    q_year_match = re.search(r"\b(19\d{2}|20\d{2})\b", raw_query)
    q_year = q_year_match.group(1) if q_year_match else None

    # Fetch bounded active candidates from MongoDB
    candidates = await _get_search_candidates(super_movies_col, raw_query, limit=60)

    if not candidates:
        logger.info(f"[SMART SEARCH] type=movie query={raw_query!r} matched=False reason=no_candidates")
        return []

    scored_matches = []
    for cand in candidates:
        c_title = cand.get("title") or cand.get("name") or ""
        c_year = str(cand.get("year", "")).strip()
        c_file_count = len(cand.get("file_ids") or [])
        c_aliases = cand.get("aliases") or []
        c_gen_aliases = cand.get("generated_aliases") or []
        all_c_aliases = list(set(c_aliases + c_gen_aliases + generate_smart_aliases(c_title)))

        is_match, score, match_type = compute_smart_search_score(
            query=raw_query,
            target_title=c_title,
            aliases=all_c_aliases,
            target_year=c_year,
            query_year=q_year
        )

        if is_match and score >= 75.0:
            logger.info(
                f"[SMART SEARCH] type=movie query={raw_query!r} candidate={c_title!r} match_type={match_type} confidence={score:.1f}"
            )
            scored_matches.append((score, c_file_count, cand))

    scored_matches.sort(key=lambda x: (x[0], x[1]), reverse=True)
    matched = [cand for score, f_count, cand in scored_matches]
    if len(_SUPER_SEARCH_CACHE) > 500:
        _SUPER_SEARCH_CACHE.clear()
    _SUPER_SEARCH_CACHE[("movie", raw_query.lower())] = (time.monotonic(), matched)
    return matched


async def list_all_super_movies() -> list[dict]:
    """List all active Super Movie records."""
    cursor = super_movies_col.find({"status": {"$ne": "deleted"}})
    return [doc async for doc in cursor]


async def delete_super_movie(movie_id: str) -> bool:
    """
    Completely and permanently delete Super Movie filter and its announcement records from the database.
    """
    try:
        raw_id = str(movie_id or "").strip()
        if not raw_id:
            return False
        q_or = []
        if ObjectId.is_valid(raw_id):
            q_or.append({"_id": ObjectId(raw_id)})
        q_or.append({"_id": raw_id})
        
        await super_movies_col.delete_many({"$or": q_or})

        # Delete all announcement records
        await announcements_col.delete_many({
            "$or": [
                {"filter_id": raw_id},
                {"content_id": raw_id},
                {"series_id": raw_id},
                {"announcement_key": f"movie:{raw_id}"},
                {"announcement_key": raw_id},
                {"ann_key": f"movie:{raw_id}"},
                {"ann_key": raw_id}
            ]
        })
        return True
    except Exception as e:
        logger.error(f"[DELETE SUPER MOVIE ERROR] movie_id={movie_id}: {e}")
        return False


async def update_super_movie(movie_id: str, fields: dict) -> bool:
    """Update metadata of an existing Super Movie."""
    try:
        data = dict(fields)
        if "title" in data and data["title"]:
            clean_name = clean_series_title(data["title"])
            data["title"] = clean_name
            data["normalized_name"] = _normalize(clean_name)
        data["updated_at"] = datetime.utcnow()
        res = await super_movies_col.update_one(
            {"_id": ObjectId(movie_id)},
            {"$set": data}
        )
        return res.modified_count > 0 or res.matched_count > 0
    except Exception as e:
        logger.error(f"[UPDATE SUPER MOVIE ERROR] movie_id={movie_id}: {e}")
        return False


async def update_super_movie_second_name(movie_id: str, second_name: str | None) -> bool:
    """
    Set, update, or remove the Second Filter Name (Alias) for a Super Movie filter.
    Preserves original title, file IDs, and other metadata.
    """
    try:
        movie = await get_super_movie(movie_id)
        if not movie:
            return False
        
        sec = str(second_name or "").strip() if second_name else None
        update_set = {
            "second_name": sec if sec else None,
            "updated_at": datetime.utcnow()
        }
        
        cur_aliases = list(movie.get("aliases") or [])
        if sec:
            clean_sec = clean_series_title(sec)
            if clean_sec not in cur_aliases:
                cur_aliases.append(clean_sec)
            if sec not in cur_aliases:
                cur_aliases.append(sec)
        elif not sec and movie.get("second_name"):
            old_sec = movie.get("second_name")
            cur_aliases = [a for a in cur_aliases if a != old_sec and a != clean_series_title(old_sec)]
            
        update_set["aliases"] = cur_aliases
        cur_gen = list(movie.get("generated_aliases") or [])
        update_set["search_aliases"] = list(dict.fromkeys(cur_aliases + cur_gen))
        
        res = await super_movies_col.update_one(
            {"_id": ObjectId(movie_id)},
            {"$set": update_set}
        )
        
        # Verify DB Update immediately
        fresh = await get_super_movie(movie_id)
        if fresh and (fresh.get("second_name") == sec):
            logger.info(
                f"[SECOND FILTER NAME SAVED]\n"
                f"filter_id={movie_id}\n"
                f"primary_name={fresh.get('title')}\n"
                f"second_filter_name={fresh.get('second_name')}"
            )
            return True
        return res.modified_count > 0 or res.matched_count > 0
    except Exception as e:
        logger.error(f"[UPDATE SUPER MOVIE SECOND NAME ERROR] movie_id={movie_id}: {e}")
        return False


async def update_series_second_name(series_id: str, second_name: str | None) -> bool:
    """
    Set, update, or remove the Second Filter Name (Alias) for a Super Series filter.
    Preserves original series name, seasons, and other metadata.
    """
    try:
        series_doc = await get_series(series_id)
        if not series_doc:
            return False
        
        sec = str(second_name or "").strip() if second_name else None
        update_set = {
            "second_name": sec if sec else None,
            "updated_at": datetime.utcnow()
        }
        
        cur_aliases = list(series_doc.get("aliases") or [])
        if sec:
            clean_sec = clean_series_title(sec)
            if clean_sec not in cur_aliases:
                cur_aliases.append(clean_sec)
            if sec not in cur_aliases:
                cur_aliases.append(sec)
        elif not sec and series_doc.get("second_name"):
            old_sec = series_doc.get("second_name")
            cur_aliases = [a for a in cur_aliases if a != old_sec and a != clean_series_title(old_sec)]
            
        update_set["aliases"] = cur_aliases
        cur_gen = list(series_doc.get("generated_aliases") or [])
        update_set["search_aliases"] = list(dict.fromkeys(cur_aliases + cur_gen))
        
        res = await series_col.update_one(
            {"_id": ObjectId(series_id)},
            {"$set": update_set}
        )
        
        # Verify DB Update immediately
        fresh = await get_series(series_id)
        if fresh and (fresh.get("second_name") == sec):
            logger.info(
                f"[SECOND FILTER NAME SAVED]\n"
                f"filter_id={series_id}\n"
                f"primary_name={fresh.get('name')}\n"
                f"second_filter_name={fresh.get('second_name')}"
            )
            return True
        return res.modified_count > 0 or res.matched_count > 0
    except Exception as e:
        logger.error(f"[UPDATE SERIES SECOND NAME ERROR] series_id={series_id}: {e}")
        return False


async def resolve_series_episode_group_context(
    series_id: str,
    season: int,
    episode: int,
    filename: str,
    caption: str = "",
    detected_lang: str = None,
    detected_qual: str = None,
    original_language: str = None,
    batch_files: list = None
) -> tuple[str | None, str | None, bool]:
    """
    Authoritative Series Episode Group Continuity & Parent Linking Resolver.
    
    Rules:
    1. Identifies exact Series Name, Season, Episode.
    2. Inspects filename/caption for explicit quality and explicit language.
       If both are explicitly specified in the filename/caption, uses them.
    3. If language is missing, uses the series's original_language (normalized).
       If original_language is not available, inherits the established group language or primary series language.
    4. If quality is missing, uses established group quality for that season or defaults to '720p'.
    5. Always attaches single episodes (e.g. S01E05) into the parent series document safely.
    """
    from plugins.pm_filter import detect_file_languages
    from plugins.series import extract_quality_from_filename
    from utils import normalize_language_name

    raw_qual = extract_quality_from_filename(filename)
    if (not raw_qual or raw_qual == "Unknown") and detected_qual and detected_qual != "Unknown":
        raw_qual = detected_qual
    has_exp_qual = bool(raw_qual and raw_qual != "Unknown")

    exp_langs = detect_file_languages(filename, caption=caption, default=None)
    if not exp_langs and detected_lang:
        exp_langs = [detected_lang]
    has_exp_lang = bool(exp_langs and len(exp_langs) > 0)

    # Resolve normalized original/fallback language
    norm_orig = normalize_language_name(original_language) if original_language else None
    if not norm_orig and series_id:
        try:
            s_doc = await get_series(series_id)
            if s_doc:
                if s_doc.get("original_language"):
                    norm_orig = normalize_language_name(s_doc.get("original_language")) or s_doc.get("original_language")
                elif s_doc.get("languages") and len(s_doc.get("languages")) > 0:
                    norm_orig = normalize_language_name(s_doc.get("languages")[0]) or s_doc.get("languages")[0]
        except Exception:
            pass

    if not norm_orig:
        norm_orig = "English"

    # If both quality and language are explicitly present in the filename
    if has_exp_qual and has_exp_lang:
        return (exp_langs[0], raw_qual, True)

    # Inspect existing episode records for this series + season
    existing_records = []
    if series_id:
        try:
            cursor = sfiles_col.find({"series_id": _sid_query(series_id), "season": int(season)})
            async for doc in cursor:
                existing_records.append(doc)
        except Exception:
            pass

    # Incorporate batch_files if available
    if batch_files:
        for bf in batch_files:
            if bf.get("season") == int(season):
                existing_records.append(bf)

    # Group existing records by (language, quality)
    groups = {}
    for r in existing_records:
        l = r.get("language")
        q = r.get("quality")
        ep = r.get("episode")
        if not l or not q or q == "Unknown":
            continue
        grp_key = (l, q)
        if grp_key not in groups:
            groups[grp_key] = set()
        if ep is not None:
            try:
                groups[grp_key].add(int(ep))
            except (ValueError, TypeError):
                pass

    # Case 1: No established groups in database / batch yet
    if not groups:
        target_l = exp_langs[0] if has_exp_lang else norm_orig
        target_q = raw_qual if has_exp_qual else "720p"
        return (target_l, target_q, True)

    # Case 2: Exactly ONE established group exists for this Season (e.g. Malayalam 1080p)
    if len(groups) == 1:
        (established_lang, established_qual), eps = list(groups.items())[0]

        if has_exp_lang and exp_langs[0] != established_lang:
            target_q = raw_qual if has_exp_qual else established_qual
            return (exp_langs[0], target_q, True)

        if has_exp_qual and raw_qual != established_qual:
            target_l = exp_langs[0] if has_exp_lang else established_lang
            return (target_l, raw_qual, True)

        final_l = exp_langs[0] if has_exp_lang else established_lang
        final_q = raw_qual if has_exp_qual else established_qual
        return (final_l, final_q, True)

    # Case 3: Multiple groups exist for this Season
    # 3a. Filename has explicit language
    if has_exp_lang:
        target_lang = exp_langs[0]
        matching_groups = [(l, q, eps) for (l, q), eps in groups.items() if l == target_lang]
        if matching_groups:
            if has_exp_qual:
                return (target_lang, raw_qual, True)
            missing_in = [mg for mg in matching_groups if episode not in mg[2]]
            if missing_in:
                return (target_lang, missing_in[0][1], True)
            return (target_lang, matching_groups[0][1], True)
        return (target_lang, raw_qual if has_exp_qual else "720p", True)

    # 3b. Filename has explicit quality
    if has_exp_qual:
        target_qual = raw_qual
        matching_groups = [(l, q, eps) for (l, q), eps in groups.items() if q == target_qual]
        if matching_groups:
            missing_in = [mg for mg in matching_groups if episode not in mg[2]]
            if missing_in:
                return (missing_in[0][0], target_qual, True)
            return (matching_groups[0][0], target_qual, True)
        return (norm_orig, target_qual, True)

    # 3c. Neither language nor quality is explicit in filename
    missing_in = [((l, q), eps) for (l, q), eps in groups.items() if episode not in eps]
    if missing_in:
        (res_l, res_q), _ = missing_in[0]
        return (res_l, res_q, True)

    (first_l, first_q), _ = list(groups.items())[0]
    return (first_l or norm_orig, first_q or "720p", True)


async def find_matching_super_movie(file_name: str, caption: str = "") -> dict | None:
    """
    Strict identity matcher for incoming movie file against existing Super Movie filters.
    Requires EXACT Title + Release Year match or exact IMDb ID match to prevent cross-contamination.
    """
    if not file_name:
        return None

    from utils import extract_release_year, normalize_title_for_matching, match_movie_identity

    # Reject series files immediately
    token_text = " " + re.sub(r"[\._\-\+\[\]\(\)\{\}]", " ", file_name) + " "
    if re.search(r"(?i)\b(?:s\d{1,2}[\s\.\-_]?e\d{1,4}|\d{1,2}x\d{1,4}|(?:season|series)\s*\d{1,2}|ep(?:isode)?\s*\d{1,4})\b", token_text):
        return None

    # 1. Check IMDb ID in caption or filename (e.g. tt1234567)
    imdb_match = re.search(r"\b(tt\d{7,10})\b", f"{file_name} {caption}", re.I)
    if imdb_match:
        imdb_id = imdb_match.group(1).lower()
        doc = await super_movies_col.find_one({"imdb_id": imdb_id, "status": {"$ne": "deleted"}})
        if doc:
            return doc

    # 2. Extract release year and normalized title
    file_year = extract_release_year(file_name, caption)
    norm_title = normalize_title_for_matching(file_name)

    if not norm_title:
        return None

    candidates = await get_cached_active_movies()

    if not candidates:
        return None

    known_years = set()
    for cand in candidates:
        c_yr = str(cand.get("year", "")).strip()
        if c_yr and c_yr not in ["N/A", "None", "0", ""]:
            known_years.add(c_yr)

    for cand in candidates:
        c_title = cand.get("title", "")
        c_year = cand.get("year")
        c_imdb = cand.get("imdb_id")
        c_tmdb = cand.get("tmdb_id")
        c_aliases = []
        if cand.get("second_name"):
            c_aliases.append(cand.get("second_name"))
        if cand.get("aliases"):
            c_aliases.extend(cand.get("aliases"))
        c_aliases = list(dict.fromkeys(c_aliases))

        matched, reason = match_movie_identity(
            {"file_name": file_name, "caption": caption},
            requested_title=c_title,
            requested_year=c_year,
            imdb_id=c_imdb,
            tmdb_id=c_tmdb,
            known_conflicts=known_years,
            target_aliases=c_aliases
        )
        if matched:
            return cand
        else:
            if reason == "YEAR_MISMATCH":
                logger.info(f"[AUTO MOVIE FILTER SYNC SKIP]\nreason=YEAR_MISMATCH\nfilter_title={c_title}\nfilter_year={c_year}\nfile_year={file_year}\nfile_name={file_name}")

    return None


async def resync_super_movie_filter(movie_id: str) -> dict | None:
    """
    Repairs and re-synchronizes an existing Super Movie Filter by removing any wrong-year
    or mismatched files, retaining only strictly matching files.
    """
    from database.ia_filterdb import get_file_details
    from plugins.pm_filter import detect_file_languages
    from plugins.series import extract_quality_from_filename
    from utils import match_movie_identity

    movie = await get_super_movie(movie_id)
    if not movie:
        return None

    mid = str(movie["_id"])
    title = movie.get("title", "")
    year = movie.get("year")
    imdb_id = movie.get("imdb_id")
    tmdb_id = movie.get("tmdb_id")
    old_fids = movie.get("file_ids") or []

    movie_aliases = []
    if movie.get("second_name"):
        movie_aliases.append(movie.get("second_name"))
    if movie.get("aliases"):
        movie_aliases.extend(movie.get("aliases"))
    movie_aliases = list(dict.fromkeys(movie_aliases))

    valid_fids = []
    removed_fids = []
    new_langs = set()
    new_quals = set()

    for fid in old_fids:
        fdoc = await get_file_details(fid)
        if not fdoc:
            removed_fids.append(fid)
            continue
        
        is_match, reason = match_movie_identity(
            fdoc,
            requested_title=title,
            requested_year=year,
            imdb_id=imdb_id,
            tmdb_id=tmdb_id,
            target_aliases=movie_aliases
        )
        if is_match:
            valid_fids.append(fid)
            fname = fdoc.get("file_name", "")
            caption = fdoc.get("caption", "") or ""
            langs = detect_file_languages(fname, caption, default=None)
            if not langs and movie:
                orig_l = movie.get("original_language")
                langs = [orig_l] if orig_l else ["English"]
            for l in langs:
                if l:
                    new_langs.add(l)
            q = extract_quality_from_filename(fname)
            if q and q != "Unknown":
                new_quals.add(q)
        else:
            removed_fids.append(fid)
            logger.info(f"[RESYNC MOVIE REJECT]\nmovie_id={mid}\ntitle={title}\nyear={year}\nfile_name={fdoc.get('file_name')}\nreason={reason}")

    # Update database
    set_dict = {
        "file_ids": valid_fids,
        "languages": list(new_langs) if new_langs else (movie.get("languages") or []),
        "qualities": list(new_quals) if new_quals else (movie.get("qualities") or []),
        "updated_at": datetime.utcnow()
    }
    if valid_fids and (movie.get("coming_soon") or movie.get("status") == "coming_soon"):
        set_dict["status"] = "active"
        set_dict["coming_soon"] = False
        logger.info(f"[COMING SOON ACTIVATED] super movie {title} activated with {len(valid_fids)} files via resync")

    await super_movies_col.update_one(
        {"_id": ObjectId(mid)},
        {"$set": set_dict}
    )

    stats = {
        "movie_id": mid,
        "title": title,
        "year": str(year),
        "total_initial": len(old_fids),
        "valid_retained": len(valid_fids),
        "removed_mismatches": len(removed_fids),
        "languages": list(new_langs),
        "qualities": list(new_quals)
    }
    logger.info(f"[RESYNC MOVIE FINISHED]\nstats={stats}")
    return stats


async def sync_movie_filter_for_files(file_docs, *, trigger="file_add"):
    """
    Central helper to automatically synchronize new movie files into existing Super Movie Filter(s).
    Additive, idempotent, preserves all existing file_ids and metadata.
    """
    if not file_docs:
        return
    if isinstance(file_docs, dict):
        file_docs = [file_docs]

    from plugins.pm_filter import detect_file_languages
    from plugins.series import extract_quality_from_filename
    from utils import normalize_language_name

    # Group file_docs by matching Super Movie
    matched_updates = {}

    for fdoc in file_docs:
        try:
            fid = fdoc.get("file_id")
            if not fid:
                continue
            fname = fdoc.get("file_name", "")
            caption = fdoc.get("caption", "") or ""

            movie = await find_matching_super_movie(fname, caption)
            if not movie:
                logger.info(f"[AUTO MOVIE FILTER SYNC SKIP]\nreason=no_existing_filter\nfile_name={fname}\ntrigger={trigger}")
                continue

            langs = detect_file_languages(fname, caption, default=None)
            if not langs and movie:
                orig_l = movie.get("original_language")
                if orig_l:
                    orig_l = normalize_language_name(orig_l) or orig_l
                elif movie.get("languages") and len(movie.get("languages")) > 0:
                    orig_l = movie.get("languages")[0]
                else:
                    orig_l = "Malayalam"
                langs = [orig_l]
            qual = extract_quality_from_filename(fname)
            if not qual or qual == "Unknown":
                qual = (movie.get("qualities") or ["720p"])[0] if movie.get("qualities") else "720p"

            mid = str(movie["_id"])
            if mid not in matched_updates:
                matched_updates[mid] = {
                    "movie": movie,
                    "new_file_ids": [],
                    "new_langs": set(),
                    "new_quals": set()
                }

            existing_fids = set(movie.get("file_ids") or [])
            if fid not in existing_fids and fid not in matched_updates[mid]["new_file_ids"]:
                matched_updates[mid]["new_file_ids"].append(fid)
            
            for l in langs:
                if l and l not in (movie.get("languages") or []):
                    matched_updates[mid]["new_langs"].add(l)
            if qual and qual != "Unknown" and qual not in (movie.get("qualities") or []):
                matched_updates[mid]["new_quals"].add(qual)
        except Exception as fe:
            logger.error(f"[AUTO MOVIE FILTER SYNC ERROR]\nfile_id={fdoc.get('file_id')}\nerror={fe}", exc_info=True)

    for mid, info in matched_updates.items():
        try:
            movie = info["movie"]
            new_fids = info["new_file_ids"]
            new_langs = list(info["new_langs"])
            new_quals = list(info["new_quals"])
            existing_fids = movie.get("file_ids") or []
            title = movie.get("title", "")
            year = movie.get("year", "N/A")

            if not new_fids and not new_langs and not new_quals:
                logger.info(
                    f"[AUTO MOVIE FILTER SYNC]\n"
                    f"movie_id={mid}\n"
                    f"title={title}\n"
                    f"year={year}\n"
                    f"new_files=0\n"
                    f"reason=already_linked\n"
                    f"trigger={trigger}"
                )
                continue

            update_op = {
                "$set": {
                    "updated_at": datetime.utcnow()
                }
            }
            was_coming_soon = bool(movie.get("coming_soon") or movie.get("status") == "coming_soon")
            if new_fids:
                update_op["$addToSet"] = {"file_ids": {"$each": new_fids}}
                if was_coming_soon:
                    update_op["$set"]["status"] = "active"
                    update_op["$set"]["coming_soon"] = False
                    logger.info(f"[COMING SOON ACTIVATED] super movie {title} activated with {len(new_fids)} new files via sync")
            
            merged_langs = list(dict.fromkeys((movie.get("languages") or []) + new_langs))
            merged_quals = list(dict.fromkeys((movie.get("qualities") or []) + new_quals))
            update_op["$set"]["languages"] = merged_langs
            update_op["$set"]["qualities"] = merged_quals

            await super_movies_col.update_one({"_id": ObjectId(mid)}, update_op)

            if new_fids and (was_coming_soon or not movie.get("announcement_sent")):
                try:
                    if not await is_announcement_sent(f"movie:{mid}", filter_type="movie", filter_id=str(mid)):
                        await schedule_delayed_filter_announcement(filter_type="movie", filter_id=str(mid), delay=10)
                except Exception as ae:
                    logger.warning(f"[AUTO MOVIE SYNC ANNOUNCEMENT ERROR] {ae}")

            total_files = len(existing_fids) + len(new_fids)
            logger.info(
                f"[AUTO MOVIE FILTER SYNC]\n"
                f"movie_id={mid}\n"
                f"title={title}\n"
                f"year={year}\n"
                f"new_files={len(new_fids)}\n"
                f"existing_files={len(existing_fids)}\n"
                f"total_files={total_files}\n"
                f"new_languages={', '.join(new_langs) or 'None'}\n"
                f"new_qualities={', '.join(new_quals) or 'None'}\n"
                f"trigger={trigger}"
            )

            verify_doc = await get_super_movie(mid)
            if verify_doc:
                v_fids = verify_doc.get("file_ids") or []
                all_present = all(nf in v_fids for nf in new_fids)
                if all_present:
                    logger.info(
                        f"[AUTO MOVIE FILTER SYNC VERIFY]\n"
                        f"result=SUCCESS\n"
                        f"movie_id={mid}\n"
                        f"files={len(v_fids)}"
                    )
                else:
                    logger.error(
                        f"[AUTO MOVIE FILTER SYNC VERIFY]\n"
                        f"result=FAILED\n"
                        f"movie_id={mid}\n"
                        f"expected={total_files}\n"
                        f"found={len(v_fids)}"
                    )
        except Exception as e:
            logger.error(
                f"[AUTO MOVIE FILTER SYNC ERROR]\n"
                f"movie_id={mid}\n"
                f"title={info.get('movie', {}).get('title', '')}\n"
                f"error={e}",
                exc_info=True
            )
    return len(matched_updates) > 0


async def sync_series_filter_for_files(file_docs, *, trigger="file_add"):
    """
    Central helper to automatically synchronize incoming series files into matching Series Filter(s).
    Uses strict match_automatic_series_file: {SERIES NAME} {SxxEyy} {REMAINING METADATA}.
    Extracts Series Name, Season, Episode, Language, Quality and inserts into sfiles_col and updates series_col.
    Applies group continuity and orphan protection.
    """
    if not file_docs:
        return
    if isinstance(file_docs, dict):
        file_docs = [file_docs]

    from utils import match_automatic_series_file, normalize_language_name

    active_series_list = await get_cached_active_series()
    if not active_series_list:
        return

    for fdoc in file_docs:
        try:
            fid = fdoc.get("file_id")
            if not fid:
                continue
            fname = fdoc.get("file_name", "")
            caption = fdoc.get("caption", "") or ""
            fsize = fdoc.get("file_size", 0)

            for series_doc in active_series_list:
                series_name = series_doc.get("name", "")
                if not series_name:
                    continue

                s_aliases = []
                if series_doc.get("second_name"):
                    s_aliases.append(series_doc.get("second_name"))
                if series_doc.get("aliases"):
                    s_aliases.extend(series_doc.get("aliases"))
                if series_doc.get("search_aliases"):
                    s_aliases.extend(series_doc.get("search_aliases"))
                if series_doc.get("generated_aliases"):
                    s_aliases.extend(series_doc.get("generated_aliases"))
                s_aliases = list(dict.fromkeys(s_aliases))

                orig_l = series_doc.get("original_language")
                if orig_l:
                    orig_l = normalize_language_name(orig_l) or orig_l
                elif series_doc.get("languages") and len(series_doc.get("languages")) > 0:
                    orig_l = series_doc.get("languages")[0]
                else:
                    orig_l = "Malayalam"

                parsed = match_automatic_series_file(
                    target_series_name=series_name,
                    target_year=series_doc.get("year"),
                    filename=fname,
                    caption=caption,
                    original_language=orig_l,
                    target_aliases=s_aliases
                )

                if not parsed.get("matched"):
                    continue

                series_id = str(series_doc["_id"])
                season = parsed["season"]
                episode = parsed["episode"]
                detected_qual = parsed["quality"]
                detected_lang = parsed["language"]

                existing = await sfiles_col.find_one({
                    "series_id": _sid_query(series_id),
                    "file_id": str(fid)
                })
                if existing:
                    break

                # Resolve group continuity & group context
                res_lang, res_qual, is_reliable = await resolve_series_episode_group_context(
                    series_id=series_id,
                    season=season,
                    episode=episode,
                    filename=fname,
                    caption=caption,
                    detected_lang=detected_lang,
                    detected_qual=detected_qual,
                    original_language=orig_l
                )

                if not is_reliable or not res_lang:
                    res_lang = detected_lang or orig_l or "English"
                if not res_qual or res_qual == "Unknown":
                    res_qual = detected_qual if (detected_qual and detected_qual != "Unknown") else "720p"

                lang = res_lang
                qual = res_qual

                file_record = {
                    "series_id": series_id,
                    "language": lang,
                    "season": season,
                    "episode": episode,
                    "quality": qual,
                    "file_id": str(fid),
                    "file_name": fname,
                    "file_size": fsize,
                    "chat_id": fdoc.get("chat_id"),
                    "message_id": fdoc.get("message_id"),
                    "created_at": datetime.utcnow()
                }
                await sfiles_col.insert_one(file_record)
                logger.info(
                    f"[AUTO SERIES FILTER SYNC]\n"
                    f"series_id={series_id}\n"
                    f"title={series_doc.get('name')}\n"
                    f"season={season}\n"
                    f"episode={episode}\n"
                    f"quality={qual}\n"
                    f"language={lang}\n"
                    f"file={fname}\n"
                    f"trigger={trigger}"
                )

                update_fields = {}
                if lang and lang not in (series_doc.get("languages") or []):
                    update_fields.setdefault("$addToSet", {})["languages"] = lang
                if season and season not in (series_doc.get("seasons") or []):
                    update_fields.setdefault("$addToSet", {})["seasons"] = season
                if qual and qual != "Unknown" and qual not in (series_doc.get("qualities") or []):
                    update_fields.setdefault("$addToSet", {})["qualities"] = qual

                was_coming_soon = bool(series_doc.get("coming_soon") or series_doc.get("status") == "coming_soon")
                if was_coming_soon:
                    update_fields.setdefault("$set", {})["status"] = "active"
                    update_fields.setdefault("$set", {})["coming_soon"] = False

                if update_fields:
                    await series_col.update_one({"_id": ObjectId(series_id)}, update_fields)

                if was_coming_soon or not series_doc.get("announcement_sent"):
                    try:
                        if not await is_announcement_sent(f"series:{series_id}", filter_type="series", filter_id=str(series_id)):
                            await schedule_delayed_filter_announcement(filter_type="series", filter_id=str(series_id), delay=10)
                    except Exception as ae:
                        logger.warning(f"[AUTO SERIES SYNC ANNOUNCEMENT ERROR] {ae}")
                break
        except Exception as e:
            logger.error(f"[AUTO SERIES FILTER SYNC ERROR] {e}", exc_info=True)


async def sync_existing_movie_filter(movie_id: str) -> dict:
    """
    Admin helper to resync an existing Super Movie Filter by searching ia_filterdb
    for strictly matching title/year files, removing mismatched files, rebuilding languages & qualities.
    """
    movie = await get_super_movie(movie_id)
    if not movie or movie.get("status") == "deleted":
        return {"success": False, "error": "Movie not found"}

    title = movie.get("title", "")
    year = movie.get("year")
    imdb_id = movie.get("imdb_id")
    tmdb_id = movie.get("tmdb_id")
    clean_title = clean_series_title(title)
    
    movie_aliases = []
    if movie.get("second_name"):
        movie_aliases.append(movie.get("second_name"))
    if movie.get("aliases"):
        movie_aliases.extend(movie.get("aliases"))
    movie_aliases = list(dict.fromkeys(movie_aliases))
    
    from database.ia_filterdb import col, sec_col, MULTIPLE_DATABASE, get_search_results, get_file_details
    from plugins.pm_filter import detect_file_languages
    from plugins.series import extract_quality_from_filename
    from utils import match_movie_identity, extract_release_year, normalize_title_for_matching

    candidate_docs = []
    seen_fids = set()

    search_queries = [clean_title] + movie_aliases
    for sq in list(dict.fromkeys(search_queries)):
        if not sq:
            continue
        files, _, _ = await get_search_results(0, sq, max_results=500, offset=0, filter=True)
        for f in (files or []):
            fid = f.get("file_id")
            if fid and fid not in seen_fids:
                seen_fids.add(fid)
                candidate_docs.append(f)

    existing_fids = movie.get("file_ids") or []
    for fid in existing_fids:
        if fid not in seen_fids:
            seen_fids.add(fid)
            fdoc = await get_file_details(fid)
            if fdoc:
                candidate_docs.append(fdoc)

    # Detect known conflicting years for this normalized title
    known_conflicts = set()
    norm_req = normalize_title_for_matching(title)
    for d in candidate_docs:
        fn = d.get("file_name", "")
        if normalize_title_for_matching(fn) == norm_req:
            fy = extract_release_year(fn, d.get("caption", ""))
            if fy:
                known_conflicts.add(fy)

    valid_fids = []
    removed_fids = []
    all_langs = set()
    all_quals = set()

    for f in candidate_docs:
        fid = f.get("file_id")
        if not fid:
            continue
        fname = f.get("file_name", "")
        cap = f.get("caption", "") or ""
        
        is_match, reason = match_movie_identity(
            f,
            requested_title=title,
            requested_year=year,
            imdb_id=imdb_id,
            tmdb_id=tmdb_id,
            known_conflicts=known_conflicts,
            target_aliases=movie_aliases
        )

        if is_match:
            valid_fids.append(fid)
            flangs = detect_file_languages(fname, cap)
            fqual = extract_quality_from_filename(fname)
            for l in flangs:
                if l:
                    all_langs.add(l)
            if fqual and fqual != "Unknown":
                all_quals.add(fqual)
        else:
            removed_fids.append(fid)
            logger.info(f"[SYNC MOVIE FILTER REJECT]\nmovie_id={movie_id}\ntitle={title}\nyear={year}\nfile_name={fname}\nreason={reason}")

    valid_fids = list(dict.fromkeys(valid_fids))
    languages_list = list(all_langs) if all_langs else (movie.get("languages") or [])
    qualities_list = list(all_quals) if all_quals else (movie.get("qualities") or [])

    await super_movies_col.update_one(
        {"_id": ObjectId(movie_id)},
        {
            "$set": {
                "file_ids": valid_fids,
                "languages": languages_list,
                "qualities": qualities_list,
                "updated_at": datetime.utcnow()
            }
        }
    )

    logger.info(
        f"[AUTO MOVIE FILTER SYNC]\n"
        f"movie_id={movie_id}\n"
        f"title={title}\n"
        f"year={year}\n"
        f"total_files={len(valid_fids)}\n"
        f"removed_mismatches={len(removed_fids)}\n"
        f"trigger=admin_resync"
    )

    return {
        "success": True,
        "total_files": len(valid_fids),
        "removed_mismatches": len(removed_fids),
        "languages": languages_list,
        "qualities": qualities_list
    }


async def sync_existing_series_filter(series_id: str, client = None) -> dict:
    """Helper to resync a Series filter with the stored files database."""
    from plugins.series import sync_existing_series_filter as _sync_func
    return await _sync_func(series_id, client=client)


async def get_movie_files_for_identity(title: str, year: str | int = None, imdb_id: str = None, tmdb_id: str = None) -> list:
    from database.ia_filterdb import get_search_results
    from utils import match_movie_identity, normalize_title_for_matching, extract_release_year

    clean_title = clean_series_title(title)
    files, _, _ = await get_search_results(0, clean_title, max_results=500, offset=0, filter=True)
    if not files:
        return []

    # Detect known conflicting years for this normalized title
    known_conflicts = set()
    norm_req = normalize_title_for_matching(title)
    for d in files:
        fn = d.get("file_name", "")
        if normalize_title_for_matching(fn) == norm_req:
            fy = extract_release_year(fn, d.get("caption", ""))
            if fy:
                known_conflicts.add(fy)

    matched = []
    seen = set()
    for f in files:
        fid = f.get("file_id")
        if fid and fid not in seen:
            is_match, reason = match_movie_identity(
                f,
                requested_title=title,
                requested_year=year,
                imdb_id=imdb_id,
                tmdb_id=tmdb_id,
                known_conflicts=known_conflicts
            )
            if is_match:
                seen.add(fid)
                matched.append(f)

    return matched


async def scan_movie_batch_by_name_year(
    title: str,
    year: str | int = None,
    imdb_id: str = None,
    tmdb_id: str = None,
    original_language: str = None,
) -> dict:
    """
    Dedicated batch scanner to find ONLY files belonging strictly to an exact movie name + release year.
    Queries database candidates broadly, extracts release year, enforces strict Name + Year
    matching, and returns structured batch scan results.
    """
    from utils import match_automatic_movie_file, is_video_file, is_subtitle_file, normalize_language_name
    from plugins.pm_filter import detect_file_languages, resolve_file_language
    from plugins.series import extract_quality_from_filename, get_movie_candidates

    logger.info(
        f"[AUTO MOVIE BATCH] START\n"
        f"title={title}\n"
        f"year={year}\n"
        f"original_language={original_language}"
    )

    req_year_str = str(year).strip() if (year and str(year).strip() not in ["N/A", "None", "0", ""]) else None

    # Retrieve candidate files broadly
    candidate_docs = await get_movie_candidates(0, title=title, year=year, limit=500)
    scanned_count = len(candidate_docs)
    logger.info(f"[AUTO MOVIE BATCH] SCANNED count={scanned_count}")

    matching_files = []
    year_mismatch_count = 0
    title_mismatch_count = 0
    unknown_year_count = 0
    series_count = 0

    for fdoc in candidate_docs:
        if not is_video_file(fdoc) or is_subtitle_file(fdoc):
            continue
        fname = fdoc.get("file_name", "")
        cap = fdoc.get("caption", "") or ""

        parsed = match_automatic_movie_file(
            target_movie_name=title,
            target_year=year,
            filename=fname,
            caption=cap,
            original_language=original_language,
            imdb_id=imdb_id,
            tmdb_id=tmdb_id
        )

        if parsed.get("matched"):
            l_val = parsed.get("language") or original_language or "English"
            q_val = parsed.get("quality") or "Unknown"

            fdoc_copy = dict(fdoc)
            fdoc_copy["language"] = l_val
            fdoc_copy["quality"] = q_val
            fdoc_copy["title"] = title
            matching_files.append(fdoc_copy)
        else:
            reason = str(parsed.get("reason", "")).lower()
            if "year_mismatch" in reason:
                year_mismatch_count += 1
            elif "year_not_found" in reason:
                unknown_year_count += 1
            elif "is_series" in reason:
                series_count += 1
            else:
                title_mismatch_count += 1

    logger.info(f"[AUTO MOVIE BATCH] MATCHED count={len(matching_files)}")
    logger.info(f"[AUTO MOVIE BATCH] REJECTED YEAR count={year_mismatch_count}")
    logger.info(f"[AUTO MOVIE BATCH] REJECTED TITLE count={title_mismatch_count}")
    logger.info("[AUTO MOVIE BATCH] COMPLETE")

    result = {
        "title": title,
        "year": req_year_str,
        "files_scanned": scanned_count,
        "matching_files": matching_files,
        "year_mismatch": year_mismatch_count,
        "title_mismatch": title_mismatch_count,
        "unknown_year": unknown_year_count,
        "series_count": series_count,
        "matched_count": len(matching_files),
        "all_matching_files": matching_files,
        "valid_files": matching_files,
        "total_scanned": scanned_count,
        "total_matched": len(matching_files),
        "total_rejected_year": year_mismatch_count,
        "total_rejected_title": title_mismatch_count,
        "total_new": len(matching_files),
        "total_duplicates": 0
    }
    return result


async def scan_movie_files_by_identity(
    title: str,
    year: str | int = None,
    imdb_id: str = None,
    tmdb_id: str = None,
    original_language: str = None
) -> dict:
    """Alias for scan_movie_batch_by_name_year for backward compatibility."""
    return await scan_movie_batch_by_name_year(title, year, imdb_id=imdb_id, tmdb_id=tmdb_id, original_language=original_language)


async def scan_series_batch_by_name(
    title: str,
    series_id: str = None
) -> dict:
    """
    Dedicated batch scanner for series. Uses Series Name as primary identity,
    scanning for languages, seasons, episodes, and qualities without requiring year matching.
    """
    from plugins.series import scan_sdatabase_for_series
    return await scan_sdatabase_for_series(0, title=title, season=None, series_id=series_id)


async def get_latest_filters(limit: int = 15, offset: int = 0) -> tuple[list[dict], int]:
    """
    Retrieve latest added Movie and Series filters sorted by newest first.
    Returns (page_items, total_count).
    """
    fetch_count = max(offset + limit + 20, 50)
    
    m_cursor = super_movies_col.find(
        {"status": {"$ne": "deleted"}}
    ).sort([("created_at", -1), ("_id", -1)]).limit(fetch_count)
    
    s_cursor = series_col.find(
        {"status": {"$ne": "deleted"}}
    ).sort([("created_at", -1), ("_id", -1)]).limit(fetch_count)
    
    movies = [doc async for doc in m_cursor]
    series = [doc async for doc in s_cursor]
    
    for m in movies:
        m["_filter_type"] = "movie"
    for s in series:
        s["_filter_type"] = "series"
        
    def _get_sort_time(doc):
        t = doc.get("created_at") or doc.get("updated_at")
        if isinstance(t, datetime):
            return t.timestamp()
        try:
            return doc["_id"].generation_time.timestamp()
        except Exception:
            return 0
            
    combined = sorted(movies + series, key=_get_sort_time, reverse=True)
    
    # Filter out empty movies without files unless marked coming soon
    valid_combined = []
    for item in combined:
        if item.get("_filter_type") == "movie":
            if item.get("file_ids") or item.get("coming_soon") or item.get("status") == "coming_soon":
                valid_combined.append(item)
        else:
            valid_combined.append(item)
            
    total_count = len(valid_combined)
    page_items = valid_combined[offset:offset + limit]
    return page_items, total_count



