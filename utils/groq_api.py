import os
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
USE_MOCK_ON_FAILURE = os.getenv("USE_MOCK_ON_FAILURE", "true").lower() == "true"


def get_ai_response(prompt: str, system_context: str = "") -> str:
    """Send a prompt to Groq API and return the response text."""
    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
        return _mock_ai_response(prompt)

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    messages = []
    if system_context:
        messages.append({"role": "system", "content": system_context})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1024,
    }

    resp = None
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.HTTPError as e:
        status_code = resp.status_code if resp is not None else None
        error_message = ""
        try:
            if resp is not None:
                error_json = resp.json()
                error_message = error_json.get("error", {}).get("message", "")
        except Exception:
            pass

        is_rate_or_quota_error = status_code == 429 or "quota" in error_message.lower()
        if is_rate_or_quota_error and USE_MOCK_ON_FAILURE:
            return _mock_ai_response(prompt)

        error_detail = f" Details: {error_message}" if error_message else ""
        return (
            f"Groq API error: {str(e)}."
            f"{error_detail} Please verify GROQ_API_KEY, GROQ_MODEL, and API access."
        )
    except Exception as e:
        if USE_MOCK_ON_FAILURE:
            return _mock_ai_response(prompt)
        return f"Groq API error: {str(e)}. Please check your GROQ API configuration."


def explain_gold_prediction(current_price: float, predicted_price: float, change_pct: float) -> str:
    """Generate a short AI explanation for gold price forecast."""
    direction = "increase" if change_pct >= 0 else "decline"
    prompt = (
        f"Current gold price is ₹{current_price:,.2f} INR per troy oz (approx.). "
        f"Predicted price in 30 days is ₹{predicted_price:,.2f} "
        f"({change_pct:+.2f}% expected {direction}). "
        "Give a concise, beginner-friendly investment interpretation in 3-4 sentences "
        "with practical caution and no guaranteed-return claims. Refer to amounts in INR."
    )
    return get_ai_response(prompt)


def _mock_ai_response(prompt: str) -> str:
    """Fallback mock response when API is unavailable."""
    prompt_lower = prompt.lower()
    if any(w in prompt_lower for w in ["invest", "stock", "portfolio"]):
        return (
            "Investment guidance: Diversification is important. Consider balancing equities, "
            "fixed income, gold, and cash based on your risk profile. Use SIP-style investing "
            "for consistency and review allocation every quarter."
        )
    if any(w in prompt_lower for w in ["save", "saving", "budget"]):
        return (
            "Saving guidance: Try the 50-30-20 framework and automate transfers right after salary day. "
            "Build an emergency fund for 6 months of expenses before taking higher investment risk."
        )
    if any(w in prompt_lower for w in ["gold", "commodity"]):
        return (
            "Gold outlook: Gold can hedge inflation and market uncertainty, but prices can still be volatile "
            "in the short term. Limit allocation to a reasonable share of your portfolio."
        )
    return (
        "I am your AI financial assistant. Live model access is currently unavailable, "
        "so this response is from fallback mode. Keep investing regularly and stay diversified."
    )
