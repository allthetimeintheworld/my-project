from __future__ import annotations

import re
import time
import contextlib
import os
from typing import List, Optional

from fastapi import FastAPI, Form, UploadFile, File, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

app = FastAPI(title="Fact & Bias Analysis API", version="0.1.0")

# Get the directory where this main.py file is located
current_dir = os.path.dirname(os.path.abspath(__file__))
templates_dir = os.path.join(current_dir, "templates")
templates = Jinja2Templates(directory=templates_dir)

# -------------------- Utility / Stub Functions --------------------
SENTENCE_SPLIT_REGEX = re.compile(r"(?<=[.!?])\s+")


def extract_claims(text: str, max_claims: int = 25) -> List[str]:
    # Naive split into sentences; filter very short pieces
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    claims = [s.strip() for s in sentences if len(s.strip()) > 10]
    return claims[:max_claims]


def retrieve_sources(claim: str) -> List[dict]:
    # Placeholder retrieval (stub)
    return [
        {
            "title": "Stub Source",
            "url": "https://google.com/source",
            "snippet": f"Evidence snippet related to: {claim[:60]}..."
        }
    ]


def verify_claim(claim: str, sources: List[dict]) -> float:
    # Placeholder: score based on length heuristic
    base = min(1.0, 0.4 + len(claim) / 200)
    return round(base, 2)


def detect_bias(text: str) -> dict:
    # Simple heuristic counts of polarized words
    polarized = ["always", "never", "disaster", "corrupt", "amazing", "evil"]
    hits = sum(text.lower().count(w) for w in polarized)
    return {"bias_score": min(1.0, hits / 10), "indicators_found": hits}


def analyze_sentiment(text: str) -> dict:
    # Rudimentary polarity via positive/negative word counts
    positive = ["good", "great", "positive", "benefit", "win"]
    negative = ["bad", "poor", "negative", "fail", "loss", "corrupt"]
    pos = sum(text.lower().count(w) for w in positive)
    neg = sum(text.lower().count(w) for w in negative)
    total = pos + neg or 1
    polarity = (pos - neg) / total  # -1 .. 1
    return {"polarity": round(polarity, 2), "positive": pos, "negative": neg}


def ai_generated_probability(text: str) -> float:
    # Placeholder: longer + formal style -> higher probability
    score = min(0.95, 0.2 + (len(text) / 2000))
    return round(score, 2)

# -------------------- Response Models --------------------
class ClaimResult(BaseModel):
    claim: str
    veracity_score: float
    sources: List[dict]

class AnalysisReport(BaseModel):
    author: Optional[str]
    total_claims: int
    claims: List[ClaimResult]
    bias: dict
    sentiment: dict
    ai_generated_probability: float
    processing_time_ms: int

# -------------------- Routes --------------------
FORM_HTML = """
<!DOCTYPE html>
<html lang='en'>
<head>
  <meta charset='UTF-8'/>
  <title>Journalist reality checker</title>
  <style>
    /* Dark mode base */
    body {
      font-family: 'Inter', system-ui, sans-serif;
      background-color: #0d1117;
      color: #c9d1d9;
      margin: 0;
      padding: 2rem;
      max-width: 960px;
      margin-left: auto;
      margin-right: auto;
      line-height: 1.6;
    }

    h1 {
      font-size: 2rem;
      font-weight: 700;
      margin-bottom: 1.5rem;
      color: #f0f6fc;
      text-align: center;
    }

    form {
      background: #161b22;
      padding: 2rem;
      border-radius: 1rem;
      box-shadow: 0 8px 24px rgba(0,0,0,0.5);
    }

    .row {
      margin-bottom: 1.5rem;
    }

    label {
      font-weight: 600;
      display: block;
      margin-bottom: 0.5rem;
      color: #8b949e;
    }

    input[type="text"],
    textarea,
    input[type="file"] {
      width: 100%;
      padding: 0.75rem;
      border-radius: 0.5rem;
      border: 1px solid #30363d;
      background: #0d1117;
      color: #c9d1d9;
      font-size: 1rem;
      transition: border 0.2s, background 0.2s;
    }

    input[type="text"]:focus,
    textarea:focus {
      border-color: #58a6ff;
      background: #161b22;
      outline: none;
    }

    textarea {
      min-height: 200px;
      resize: vertical;
    }

    button {
      background: #238636;
      color: #fff;
      border: none;
      padding: 0.75rem 1.5rem;
      font-size: 1rem;
      font-weight: 600;
      border-radius: 0.5rem;
      cursor: pointer;
      transition: background 0.2s, transform 0.1s;
    }

    button:hover {
      background: #2ea043;
    }

    button:active {
      transform: scale(0.98);
    }

    pre {
      background: #161b22;
      color: #58a6ff;
      padding: 1rem;
      border-radius: 0.5rem;
      overflow: auto;
      font-size: 0.9rem;
    }

    p {
      margin-top: 1.5rem;
      color: #8b949e;
      font-size: 0.95rem;
    }

    .footer {
      margin-top: 2rem;
      text-align: center;
      font-size: 0.85rem;
      color: #6e7681;
    }

    /* Subtle animation */
    form, h1 {
      animation: fadeIn 0.6s ease-out;
    }

    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(10px); }
      to { opacity: 1; transform: translateY(0); }
    }
  </style>
</head>
<body>
  <h1>⚖️ Journalist Truth</h1>
  <form action="/analyze" method="post" enctype="multipart/form-data">
    <div class="row">
      <label for="author">Author (optional)</label>
      <input type="text" name="author" id="author" />
    </div>
    <div class="row">
      <label for="text">Text Body</label>
      <textarea name="text" id="text" placeholder="Paste article or claims here..."></textarea>
    </div>
    <div class="row">
      <label for="file">Or Upload Text File</label>
      <input type="file" name="file" id="file" accept=".txt" />
    </div>
    <button type="submit">🔍 Analyze</button>
  </form>
  <p>POST JSON directly to <code>/analyze</code> with: <br/> <pre>{"author": "...", "text": "..."}</pre></p>
  <div class="footer">Prototype pipeline (stub retrieval / scoring). Replace stubs with real models & search.</div>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def root_form():
    return FORM_HTML

@app.post("/analyze")
async def analyze(
    request: Request,
    author: Optional[str] = Form(default=None),
    text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    start = time.time()
    if not text and file:
        content = await file.read()
        try:
            text = content.decode("utf-8")
        except Exception:  # noqa: BLE001
            return JSONResponse({"error": "File must be UTF-8 text"}, status_code=400)
    if not text:
        # Try JSON body
        body = {}
        with contextlib.suppress(Exception):  # type: ignore[name-defined]
            body = await request.json()
            text = text or body.get("text")
            author = author or body.get("author")
    if not text:
        return JSONResponse({"error": "No text provided"}, status_code=400)

    # Pipeline
    claims_raw = extract_claims(text)
    claims: List[ClaimResult] = []
    for c in claims_raw:
        sources = retrieve_sources(c)
        veracity = verify_claim(c, sources)
        claims.append(ClaimResult(claim=c, veracity_score=veracity, sources=sources))

    bias_res = detect_bias(text)
    sentiment_res = analyze_sentiment(text)
    ai_prob = ai_generated_probability(text)

    report = AnalysisReport(
        author=author,
        total_claims=len(claims),
        claims=claims,
        bias=bias_res,
        sentiment=sentiment_res,
        ai_generated_probability=ai_prob,
        processing_time_ms=int((time.time() - start) * 1000),
    )

    if "text/html" in request.headers.get("accept", ""):
        return templates.TemplateResponse(
            "report.html", {"request": request, "report": report}
        )

    # Return JSON always; browser form displays raw JSON
    return JSONResponse(report.model_dump())