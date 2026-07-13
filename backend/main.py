"""
Skillora Platform — Backend API
FastAPI + OpenRouter AI for Skillora policy & PPC law chatbot
Educational guide for platform users on verification, policies & fraud prevention
"""

from fastapi import FastAPI, Query, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import json, os, re, requests, time
import backend.rag as rag

app = FastAPI(title="Skillora API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICIES_JSON = os.path.join(BASE_DIR, "data", "indexed_policies.json")
PPC_LAWS_JSON = os.path.join(BASE_DIR, "data", "indexed_ppc_laws.json")
ANSWER_CACHE_JSON = os.path.join(BASE_DIR, "data", "query_cache.json")

# ── OpenRouter client ───────────────────────────────────────────────────────
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "openrouter/free"  # Auto-selects best available free model

HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "https://skillora.com",
    "X-Title": "Skillora Policy Guide",
}

def call_openrouter(messages: list, max_tokens: int = 800) -> str:
    """Send messages to OpenRouter and return the response text."""
    if not OPENROUTER_API_KEY:
        raise Exception("OPENROUTER_API_KEY is not set")

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
    }
    try:
        response = requests.post(OPENROUTER_BASE_URL, headers=HEADERS, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        raise Exception(f"OpenRouter API error: {e.response.status_code} - {e.response.text}")
    except Exception as e:
        raise Exception(f"OpenRouter call failed: {e}")


# ── Skillora User Types & Policy Categories ──────────────────────────────
USER_TYPES = ["Any", "Client", "Manufacturer", "Labour"]

POLICY_CATEGORIES = [
    "Any",
    "🛡️ PPC Law & Fraud Prevention",
    "✔️ Verification Process",
    "📋 Platform Policies",
    "⚖️ Dispute Resolution",
    "💼 Business Rules",
    "🔒 Data & Privacy",
    "❌ Penalties & Consequences"
]


# ══════════════════════════════════════════════════════════════════════════════
# Utility Functions
# ══════════════════════════════════════════════════════════════════════════════

def load_json(path: str) -> list:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def write_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def normalize_text(value: str) -> str:
    """Normalize query/filter text so repeated queries hit the cache."""
    value = (value or "").strip().lower()
    value = re.sub(r"\s+", " ", value)
    return value


def cache_key(query: str, user_type: str, category: str) -> str:
    language = response_language(query)
    parts = [
        normalize_text(query),
        normalize_text(user_type or "general user"),
        normalize_text(category or "general inquiry"),
        normalize_text(language),
    ]
    return "||".join(parts)


def load_answer_cache() -> dict:
    if not os.path.exists(ANSWER_CACHE_JSON):
        return {}
    try:
        with open(ANSWER_CACHE_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def get_cached_answer(query: str, user_type: str, category: str):
    cache = load_answer_cache()
    return cache.get(cache_key(query, user_type, category))


def save_cached_answer(query: str, user_type: str, category: str, answer: str):
    cache = load_answer_cache()
    key = cache_key(query, user_type, category)
    cache[key] = {
        "query": query,
        "user_type": user_type or "",
        "category": category or "",
        "language": response_language(query),
        "answer": answer,
        "updated_at": int(time.time()),
    }
    write_json(ANSWER_CACHE_JSON, cache)


def keyword_score(text: str, query: str) -> int:
    """Count unique query words (≥4 chars) found in text."""
    if not text or not query:
        return 0
    words = set(w for w in re.split(r"\W+", query.lower()) if len(w) >= 4)
    t = text.lower()
    return sum(1 for w in words if w in t)


def build_policy_context(all_policies: list, all_ppc_laws: list, query: str, max_chars: int = 80000) -> str:
    """Build context: PPC Laws first, then best-matching Skillora policies."""
    chunks = []
    total  = 0

    # Add PPC laws first (prioritize fraud/cyber sections)
    ppc_docs = sorted(
        all_ppc_laws,
        key=lambda d: keyword_score(d.get("content", "") or "", query),
        reverse=True,
    )
    for doc in ppc_docs:
        if total >= max_chars // 2:  # Half for PPC
            break
        text = (doc.get("content") or "")[:15000]
        if text.strip():
            chunks.append(f"=== PPC LAW: {doc.get('file','SECTION').upper()} ===\n{text}")
            total += len(text)

    # Add Skillora policies
    policy_docs = sorted(
        all_policies,
        key=lambda d: keyword_score(d.get("content", "") or "", query),
        reverse=True,
    )
    for doc in policy_docs:
        if total >= max_chars:
            break
        text = (doc.get("content") or "")[:15000]
        if text.strip():
            chunks.append(f"=== SKILLORA POLICY: {doc.get('file','POLICY').upper()} ===\n{text}")
            total += len(text)

    return "\n\n".join(chunks)


# ══════════════════════════════════════════════════════════════════════════════
# AI Functions (OpenRouter)
# ══════════════════════════════════════════════════════════════════════════════


ROMAN_URDU_MARKERS = {
    # Common Roman Urdu / Roman-script indicators
    "roman",
    # Pronouns / common particles
    "tum", "tujhe", "tujhy", "mujhe", "mujhy", "mujy", "hum", "ap",
    # Negation / questions (your examples like "tum na", "toh ni")
    "na", "nahi", "nai", "ni", "na-hi",
    "toh", "tho", "to",
    # Question / emphasis
    "ky", "kyu", "kyun", "kya", "ka", "ki", "ke", "ko",
    # Common verbs / polite forms
    "chahiye", "hai", "hain", "hoga", "hogi", "hmy",
    "bata", "bta", "sawal", "jawab",
    # Other frequent words
    "isliye", "thik", "wala", "wali", "ye", "yr", "yaar",
    "agr", "agar", "main", "mei", "mein", "os", "py",
    # Variants that appear often in Roman Urdu typing
    "kary", "ker", "kero", "saktay", "sakte", "sakta", "saken", "diya", "diyah", "di",
    "dena", "dijiye", "laga", "lagay", "lagta", "lagti", "lagte",
}


def response_language(query: str) -> str:
    """Return English, Roman Urdu, or Urdu based on how the user typed the query."""
    # Pure Urdu script (Arabic/Urdu Unicode block)
    urdu_chars = len(re.findall(r'[\u0600-\u06FF]', query))
    if urdu_chars > 2:
        return "Roman Urdu"  # Fallback: answer in Roman Urdu for Urdu script input
    words = set(re.findall(r"[a-zA-Z]+", query.lower()))
    marker_count = len(words & ROMAN_URDU_MARKERS)
    if marker_count >= 2 or "roman urdu" in query.lower():
        return "Roman Urdu"
    return "English"


def answer_policy_question(query: str, policy_context: str, user_type: str, category: str) -> str:
    """Answer a Skillora policy/PPC law question using context."""
    language = response_language(query)
    system_prompt = """You are a Policy & Legal Consultant specialized in Skillora platform rules and Pakistan Penal Code (PPC) fraud prevention laws.

You help Skillora users understand:
- Platform verification processes (CNIC, Affidavit, Business documents, Live selfies)
- PPC Law sections related to fraud, cyber crimes, and online transactions
- Skillora policies on disputes, penalties, and account suspension
- Role-specific guidelines for Clients, Manufacturers, and Labour

Always be practical, clear, and cite specific PPC sections or policy rules.
Never invent information. Focus on education and compliance.

Language rule:
- If RESPONSE LANGUAGE is English, answer in clear English.
- If RESPONSE LANGUAGE is Roman Urdu, answer in natural Roman Urdu using English letters only.
- Do not switch Roman Urdu answers back to formal English."""

    user_prompt = f"""Answer this question about Skillora platform policies or PPC law.

QUESTION: {query}
USER TYPE: {user_type or 'General user'}
CATEGORY: {category or 'General inquiry'}
RESPONSE LANGUAGE: {language}

POLICY & LAW CONTEXT:
{policy_context[:60000] if policy_context else "No policy documents available. Use general Skillora platform knowledge and PPC law awareness."}

Provide:
1. Direct, clear answer to the question
2. Relevant PPC law sections (if applicable)
3. Skillora policy rules or verification requirements
4. Practical advice for compliance
5. Warning about violations if relevant

Keep response educational and user-friendly."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    return call_openrouter(messages, max_tokens=1500)


def fallback_policy_answer(query: str, policy_context: str, user_type: str, category: str) -> str:
    """Extract and return relevant lines directly from indexed documents."""
    context = policy_context or ""
    language = response_language(query)

    # Score each line by keyword overlap with query
    query_words = set(w for w in re.split(r"\W+", query.lower()) if len(w) >= 3)
    lines = [line.strip() for line in context.splitlines() if line.strip() and not line.startswith("===")]

    scored = []
    for line in lines:
        if len(line) < 10 or len(line) > 400:
            continue
        line_lower = line.lower()
        score = sum(1 for w in query_words if w in line_lower)
        if score > 0:
            scored.append((score, line))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_lines = [line for _, line in scored[:12]]

    if not top_lines:
        # Return first meaningful lines from context as general answer
        top_lines = [l for l in lines if len(l) > 20][:10]

    result = "\n\n".join(top_lines) if top_lines else (
        "Indexed documents mein is sawal ka jawab nahi mila. Apna sawal thoda aur detail mein poochein." 
        if language == "Roman Urdu" else 
        "No relevant content found in the indexed documents for this query. Please rephrase your question."
    )
    return result


# ══════════════════════════════════════════════════════════════════════════════
# API Routes
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/ask")
def ask_policy_question(
    query:    str = Query(...),
    user_type: str = Query("", description="User role: Client/Manufacturer/Labour"),
    category: str = Query("", description="Policy category"),
):
    """Skillora policy & PPC law question answering."""
    try:
        cached = get_cached_answer(query, user_type, category)
        if cached:
            return {
                "answer": cached.get("answer", ""),
                "source": "cache",
                "language": cached.get("language", response_language(query)),
            }

        all_policies = load_json(POLICIES_JSON)
        all_ppc_laws = load_json(PPC_LAWS_JSON)
        policy_context = build_policy_context(all_policies, all_ppc_laws, query)

        try:
            answer = answer_policy_question(query, policy_context, user_type, category)
        except Exception:
            answer = fallback_policy_answer(query, policy_context, user_type, category)

        if answer:
            save_cached_answer(query, user_type, category, answer)
        return {
            "answer": answer,
            "source": "documents",
            "language": response_language(query),
        }
    except Exception as e:
        return {
            "answer": fallback_policy_answer(query, "", user_type, category),
            "source": "fallback",
            "language": response_language(query),
        }


@app.get("/meta")
def meta():
    """Return available user types and policy categories for filtering."""
    return {
        "user_types": USER_TYPES,
        "policy_categories": POLICY_CATEGORIES
    }


@app.get("/health")
def health():
    api_key_set = bool(OPENROUTER_API_KEY)
    policies     = len(load_json(POLICIES_JSON))
    ppc_laws     = len(load_json(PPC_LAWS_JSON))
    cached_answers = len(load_answer_cache())
    return {
        "status":          "ok",
        "api_key_set":     api_key_set,
        "model":           OPENROUTER_MODEL,
        "policies_indexed": policies,
        "ppc_laws_indexed": ppc_laws,
        "cached_answers": cached_answers,
    }


# ── Upload endpoints ───────────────────────────────────────────────────────

@app.post("/voice-ask")
async def voice_ask(
    file: UploadFile = File(...),
    user_type: str = Query(""),
    category: str = Query(""),
):
    """Accept audio file, transcribe via speech_recognition, return answer."""
    try:
        import speech_recognition as sr
        import tempfile, wave, contextlib
    except ImportError:
        raise HTTPException(status_code=500, detail="speech_recognition not installed. Run: pip install SpeechRecognition")

    # Save uploaded audio to temp file
    suffix = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        recognizer = sr.Recognizer()
        with sr.AudioFile(tmp_path) as source:
            audio_data = recognizer.record(source)
        # Try Urdu first, fallback to English
        try:
            query = recognizer.recognize_google(audio_data, language="ur-PK")
        except sr.UnknownValueError:
            query = recognizer.recognize_google(audio_data, language="en-US")
    except Exception as e:
        os.unlink(tmp_path)
        raise HTTPException(status_code=422, detail=f"Transcription failed: {e}")
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

    # Re-use /ask logic
    all_policies = load_json(POLICIES_JSON)
    all_ppc_laws = load_json(PPC_LAWS_JSON)
    policy_context = build_policy_context(all_policies, all_ppc_laws, query)
    try:
        answer = answer_policy_question(query, policy_context, user_type, category)
    except Exception as e:
        answer = fallback_policy_answer(query, policy_context, user_type, category)

    return {
        "query": query,
        "answer": answer,
        "language": response_language(query),
    }


@app.post("/upload_policies")
async def upload_policies(file: UploadFile = File(...)):
    folder = os.path.join(BASE_DIR, "data", "policies")
    return _save_and_ingest(folder, file, rag.ingest_policies)

@app.post("/upload_ppc_laws")
async def upload_ppc_laws(file: UploadFile = File(...)):
    folder = os.path.join(BASE_DIR, "data", "ppc_laws")
    return _save_and_ingest(folder, file, rag.ingest_ppc_laws)

@app.post("/upload_ppc_laws")
async def upload_ppc_laws(file: UploadFile = File(...)):
    folder = os.path.join(BASE_DIR, "data", "ppc_laws")
    return _save_and_ingest(folder, file, rag.ingest_ppc_laws)
