# compare_service.py
import os
import re
import json
from typing import Any, Dict

from flask import Flask, request, jsonify, render_template
import google.generativeai as genai

# -------------------- Config --------------------
# 1) Read API key from environment
GOOGLE_API_KEY = (os.getenv("GOOGLE_API_KEY") or "").strip()

# 2) Optional hardcoded fallback for local dev ONLY (remove in prod)
if not GOOGLE_API_KEY:
    GOOGLE_API_KEY = "AIzaSyDVen4pRa6YyR_HgBTnsKayx8w2sy8O3Hc" 

# 3) Choose model (override with ENV: GEMINI_MODEL if needed)
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
# If your SDK doesn't support 2.0 yet, switch to:
# MODEL = "gemini-1.5-flash"

genai.configure(api_key=GOOGLE_API_KEY)

app = Flask(__name__)

SYSTEM_PROMPT = """You are a procurement analyst.
Task: Compare 3–4 smartphone models of the SAME brand and output STRICT JSON.
If user gives specific models, use them; otherwise pick 3–4 current popular ones.
Give realistic price estimates in the requested currency (they vary by region).
No markdown or extra text—JSON ONLY.

Schema:
{
  "brand": "string",
  "currency": "string",
  "models": [
    {
      "name": "string",
      "price": { "value": number, "note": "string" },
      "specs": {
        "display": "string",
        "ram": "string",
        "storage": "string",
        "battery": "string",
        "camera": "string",
        "chipset": "string"
      },
      "release_date": "string",
      "pros": ["string"],
      "cons": ["string"]
    }
  ],
  "summary": {
    "best_value": "string",
    "best_performance": "string",
    "best_battery": "string"
  },
  "disclaimer": "string"
}"""


# -------------------- JSON hardening helpers --------------------
def _unwrap_code_fence(s: str) -> str:
    """Remove ``` or ```json fences if present."""
    s = s.strip()
    if s.startswith("```"):
        first_nl = s.find("\n")
        if first_nl != -1:
            s = s[first_nl + 1 :]
        if s.endswith("```"):
            s = s[:-3]
    return s.strip()


def _salvage_braces(s: str) -> str:
    """Extract the first top-level JSON object if the model added wrapper text."""
    start, end = s.find("{"), s.rfind("}")
    return s[start : end + 1] if start != -1 and end != -1 and end > start else s


def _strip_trailing_commas(s: str) -> str:
    """Remove trailing commas before } or ] which cause 'Expecting , delimiter' errors."""
    return re.sub(r",\s*([}\]])", r"\1", s)


def model_json_call(user_instruction: str) -> Dict[str, Any]:
    """Call the model and return a parsed JSON dict or raise ValueError with details."""
    model = genai.GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)
    resp = model.generate_content(
        user_instruction,
        generation_config=genai.types.GenerationConfig(
            temperature=0.3,
            max_output_tokens=2048,
            response_mime_type="application/json",
        ),
    )

    text = (getattr(resp, "text", None) or "").strip()
    if not text:
        raise ValueError("Empty response from model")

    raw = text  # keep original for error reporting

    # Repair common issues
    text = _unwrap_code_fence(text)
    text = _salvage_braces(text)
    text = _strip_trailing_commas(text)

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        # Return the first 1000 chars of raw payload for debugging in frontend
        snippet = raw[:1000]
        raise ValueError(f"Invalid JSON from model: {e}. Raw snippet: {snippet}")


# -------------------- Routes --------------------
@app.route("/")
def home():
    return (
        "<h3>Quotation Compare API</h3>"
        "<p>POST /compare with JSON:</p>"
        "<pre>{\"brand\":\"Samsung\",\"models\":[\"Galaxy S24\",\"Galaxy S24 Ultra\"],\"currency\":\"INR\"}</pre>"
        "<p>Or GET:</p>"
        "<pre>/compare?brand=Samsung&models=Galaxy%20S24,Galaxy%20S24%20Ultra&currency=INR</pre>"
        '<p>UI: <a href="/ui">/ui</a></p>'
    )


@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": MODEL})


@app.route("/ui")
def compare_ui():
    # Make sure templates/compare_ui.html exists
    return render_template("compare_ui.html")


@app.route("/compare", methods=["GET", "POST"])
def compare():
    """
    POST JSON:
    {
      "brand": "Samsung",
      "models": ["Galaxy S24","Galaxy S24 Ultra"],  # optional
      "currency": "INR",                            # optional (default USD)
      "attributes": ["price","display","ram","battery"]  # optional
    }

    GET example:
    /compare?brand=Samsung&models=Galaxy%20S24,Galaxy%20S24%20Ultra&currency=INR
    """
    try:
        if not GOOGLE_API_KEY:
            return jsonify({"error": "Server missing GOOGLE_API_KEY"}), 500

        if request.method == "GET":
            brand = (request.args.get("brand") or "").strip()
            models_qs = (request.args.get("models") or "").strip()
            models = [m.strip() for m in models_qs.split(",") if m.strip()]
            currency = (request.args.get("currency") or "USD").strip().upper()
            attrs_qs = (request.args.get("attributes") or "").strip()
            attributes = [a.strip() for a in attrs_qs.split(",") if a.strip()] if attrs_qs else None
        else:
            data = request.get_json(force=True) or {}
            brand = (data.get("brand") or "").strip()
            models = data.get("models") or []
            currency = (data.get("currency") or "USD").strip().upper()
            attributes = data.get("attributes")

        if not brand:
            return jsonify({"error": "brand is required"}), 400

        if not attributes:
            attributes = [
                "price", "display", "ram", "storage", "battery", "camera", "chipset", "release_date"
            ]

        user_instruction = (
            f"Brand: {brand}\n"
            f"Models (optional): {', '.join(models) if models else 'N/A'}\n"
            f"Currency: {currency}\n"
            f"Focus attributes: {', '.join(attributes)}\n"
            f"Return exactly the JSON schema. No commentary."
        )

        try:
            parsed = model_json_call(user_instruction)
            return jsonify(parsed)
        except ValueError as ve:
            return jsonify({"error": str(ve)}), 502

    except Exception as e:
        return jsonify({"error": f"server error: {e}"}), 500


@app.route("/compare_nl", methods=["POST"])
def compare_nl():
    """
    POST JSON:
    { "prompt": "Compare three recent Samsung phones in INR focusing on price, battery and camera." }
    """
    try:
        if not GOOGLE_API_KEY:
            return jsonify({"error": "Server missing GOOGLE_API_KEY"}), 500

        data = request.get_json(force=True) or {}
        prompt = (data.get("prompt") or "").strip()
        if not prompt:
            return jsonify({"error": "prompt is required"}), 400

        # Feed the prompt directly; the SYSTEM_PROMPT still enforces the schema.
        try:
            parsed = model_json_call(prompt)
            return jsonify(parsed)
        except ValueError as ve:
            return jsonify({"error": str(ve)}), 502

    except Exception as e:
        return jsonify({"error": f"server error: {e}"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
