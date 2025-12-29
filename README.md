# Quotation Comparison (Gemini API)

A lightweight Flask service + single-page UI that uses Google Generative AI (Gemini) to produce a normalized JSON comparison of smartphone models (same brand). The service asks the model to return a strict JSON schema with model specs, estimated prices, pros/cons, and a short summary (best value / performance / battery).

This README covers quick setup, usage, endpoints, expected output, and notes about the included minimal files.

Table of contents
- Project overview
- What’s included
- Requirements
- Setup (local)
- Environment variables
- Run the service
- Endpoints & examples
- Expected JSON schema and sample
- Files added in this minimal bundle
- Notes, limitations & troubleshooting
- Next steps / recommended additions
- License

Project overview
This project wraps a Gemini model call (via the `google.generativeai` SDK) with:
- a small Flask API that prepares a system prompt, calls the model, and attempts to repair/parse JSON returned by the model;
- a single-file web UI (`templates/compare_ui.html`) that provides a structured form, a natural-language prompt mode, and an upload panel (upload endpoint is not implemented in the backend in this minimal setup).

What’s included
- `compare_service.py` — main Flask app (API + JSON hardening helpers)
- `templates/compare_ui.html` — UI served at `/ui`
- Added in the minimal bundle:
  - `requirements.txt`
  - `.env.example`
  - `LICENSE` (MIT)
  - `sample_response.json` — example response the UI expects
  - `README.md` (this file)

Requirements
- Python 3.9+
- Network access for the Gemini API
- A valid Gemini/Google Generative AI API key

Minimal setup (local)
1. Clone the repo and enter the project directory:
   ```bash
   git clone https://github.com/vishvatech23/quotation-comparison.git
   cd quotation-comparison
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # macOS / Linux
   # .venv\Scripts\activate    # Windows (PowerShell)
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
Open an issue or submit a PR for improvements. If you add the upload endpoint or other features, include unit tests and document any extra dependencies in `requirements.txt`.
