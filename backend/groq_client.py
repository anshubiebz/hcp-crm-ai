"""
Thin wrapper around the Groq SDK so the rest of the app doesn't need to know
which model / params we're using. Centralizing this also makes it trivial to
swap gemma2-9b-it for llama-3.3-70b-versatile for heavier reasoning steps.
"""
import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "gemma2-9b-it")
FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "llama-3.3-70b-versatile")


def chat_completion(messages, model: str = None, temperature: float = 0.3, json_mode: bool = False):
    """Call Groq chat completion. Falls back to FALLBACK_MODEL if the primary model errors out."""
    model = model or DEFAULT_MODEL
    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        resp = _client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content
    except Exception:
        # Retry once with the fallback model (e.g. if gemma2-9b-it is rate limited)
        kwargs["model"] = FALLBACK_MODEL
        resp = _client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content


def extract_structured_interaction(raw_text: str, hcp_name: str = "the HCP") -> dict:
    """
    Uses the LLM to turn a free-text / chat description of a field-rep visit
    into structured CRM fields, and produces a short professional summary.
    This is the core of the "Log Interaction" tool's NLP step.
    """
    system_prompt = (
        "You are a pharmaceutical CRM assistant. A field representative will describe, "
        "in free text, an interaction they just had with a Healthcare Professional (HCP). "
        "Extract structured CRM data from it. "
        "Return ONLY a valid JSON object with exactly these keys: "
        '"interaction_type" (one of Visit, Call, Email, Conference), '
        '"products_discussed" (comma separated product names mentioned, or empty string), '
        '"topics" (short bullet-style summary of discussion topics), '
        '"sentiment" (one of Positive, Neutral, Negative - the HCP\'s overall receptiveness), '
        '"samples_distributed" (comma separated samples/qty mentioned, or empty string), '
        '"materials_shared" (comma separated brochures/materials mentioned, or empty string), '
        '"next_steps" (concrete follow-up action, or empty string), '
        '"ai_summary" (2-3 sentence professional summary suitable for a CRM record).'
    )
    user_prompt = f"HCP: {hcp_name}\nRep's raw notes:\n{raw_text}"

    content = chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        json_mode=True,
    )
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Best-effort fallback if the model didn't return clean JSON
        return {
            "interaction_type": "Visit",
            "products_discussed": "",
            "topics": raw_text[:300],
            "sentiment": "Neutral",
            "samples_distributed": "",
            "materials_shared": "",
            "next_steps": "",
            "ai_summary": raw_text[:280],
        }


def generate_talking_points(hcp_name: str, specialty: str, history_summary: str) -> str:
    system_prompt = (
        "You are a pharmaceutical sales strategy assistant helping a field rep prepare "
        "for their next visit to a Healthcare Professional. Be concise, compliant "
        "(no off-label promotion), and practical."
    )
    user_prompt = (
        f"HCP: {hcp_name}, Specialty: {specialty or 'Unknown'}\n"
        f"Summary of past interactions:\n{history_summary}\n\n"
        "Suggest 3-5 concise talking points / discussion angles for the rep's next visit."
    )
    return chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.5,
    )
