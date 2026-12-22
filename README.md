# AudioLens — Multilingual Audio & Caption Evaluation Toolkit

A reference-based audio AI quality-assurance portfolio project by Raj Rathi. Listen to original synthetic source recordings, compare authored ASR transcripts, captions and translations, and inspect explicit word/character errors, phrase evidence and measured audio-signal quality.

## What it does

- **30 original synthetic cases and 30 playable clips:** 10 transcription, 10 captioning, and 10 translation cases. English source speech; authored target outputs in Hindi, Spanish, French, German and Arabic.
- **WER / CER:** true Levenshtein edit distance, substitutions/deletions/insertions, token alignment, Unicode-aware normalization, token F1 and weighted reference-based score. Rates can exceed 100%.
- **Caption / translation rubric:** explicit required and forbidden phrases, missing-content gates, unsupported sound-tag checks and PASS/REVIEW/FAIL decisions.
- **Audio quality:** actual source PCM peak and RMS dBFS, clipping percentage, silent frames and waveform; local browser audio-file analysis without uploads or storage.
- **Interactive evaluation lab:** editable candidate, custom reference/candidate grading, case library with search and filters, responsive desktop/mobile dashboard, JSON and CSV exports, documented FastAPI endpoints.
- **Engineering:** Python, FastAPI, JavaScript, HTML/CSS, Docker, unittest, Playwright, GitHub Actions. No model API key, database or paid service required.

## Reproducible benchmark

30/30 expected fixture decisions match the authored labels (14 PASS, 5 REVIEW, 11 FAIL). Micro-averaged WER 10.82%, CER 10.23%, mean weighted score 85.5/100. These are **synthetic candidate fixture results**, not independent model accuracy or a trained ASR benchmark.

**Limitations:** evaluates supplied AI outputs; does not perform live speech recognition, generative translation, semantic adequacy scoring, speaker recognition, or MOS quality estimation. Lexical reference agreement can penalize valid paraphrases and translations. Human review is required for real-world correctness. English audio is synthesized using FFmpeg flite; multilingual target references are independently authored text. Audio noise and alert cues are generated; no third-party recordings or personal data.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn audiolens.server:app --host 127.0.0.1 --port 8590
```

Open http://127.0.0.1:8590. API docs are at `/docs`. Health endpoint: `/api/health`.

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
python -m audiolens.cli --out artifacts/benchmark.json
pip install playwright
python -m playwright install chromium
python tests/ui_check.py --screenshots test-results
```

Optional: regenerate the audio bundle with FFmpeg built with flite and libmp3lame: `PYTHONPATH=. python scripts/generate_audio.py`. Committed audio means no FFmpeg is needed for serving.

## API

| Route | Description |
|---|---|
| GET /api/health | Version, deployment commit, case/audio counts |
| GET /api/cases | Authored case references, candidates, sound metadata |
| GET /api/audio/{case_id} | Playable synthetic MP3 clip |
| GET /api/benchmark | Full reference-based fixture results and aggregates |
| POST /api/evaluate | Grade a selected case with an edited candidate |
| POST /api/custom | Grade custom reference and candidate text |

```json
{"case_id":"AL-03","candidate":"There are twelve boxes and five spare labels."}
```

## Deployment

Render Free web service, Python runtime. Build: `pip install -r requirements.txt`. Start: `uvicorn audiolens.server:app --host 0.0.0.0 --port $PORT`. Health check: `/api/health`. Free instances may sleep when inactive. No persistent services or secrets.

See [methodology](docs/methodology.md) for metrics, test assumptions and privacy.
