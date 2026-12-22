from pathlib import Path
import base64,json,os
from functools import lru_cache
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from .cases import CASES,BY_ID
from .engine import evaluate,evaluate_case,benchmark
ROOT=Path(__file__).resolve().parents[1]
app=FastAPI(title="AudioLens API",version="1.0.0",description="Reference-based audio text evaluation and measured synthetic audio quality.")
app.mount("/assets",StaticFiles(directory=ROOT/"web"),name="assets")

@lru_cache
def samples():
    return json.loads((ROOT/"audiolens"/"audio_samples.json").read_text())

class CaseInput(BaseModel):
    case_id:str=Field(max_length=20)
    candidate:str=Field(max_length=700)

class CustomInput(BaseModel):
    reference:str=Field(min_length=1,max_length=700)
    candidate:str=Field(max_length=700)
    task:Literal["Transcription","Captioning","Translation"]="Transcription"

@app.get("/")
def index():return FileResponse(ROOT/"web"/"index.html")

@app.get("/api/health")
def health():return {"status":"ok","version":"1.0.0","commit":os.getenv("RENDER_GIT_COMMIT","local"),"cases":len(CASES),"audio_clips":len(samples())}

@app.get("/api/cases")
def cases():
    return [{"audio_url":f"/api/audio/{c.id}","audio_quality":samples()[c.id]["metrics"],**c.data()} for c in CASES]

@app.get("/api/audio/{case_id}")
def audio(case_id:str):
    if case_id not in BY_ID:raise HTTPException(404,"Unknown case")
    return Response(base64.b64decode(samples()[case_id]["mp3"]),media_type="audio/mpeg",headers={"Cache-Control":"public, max-age=3600"})

@app.get("/api/benchmark")
def bench():return benchmark()

@app.post("/api/evaluate")
def grade(data:CaseInput):
    if data.case_id not in BY_ID:raise HTTPException(404,"Unknown case")
    return evaluate_case(data.case_id,data.candidate)

@app.post("/api/custom")
def custom(data:CustomInput):
    try:return evaluate(data.reference,data.candidate,task=data.task)
    except ValueError as e:raise HTTPException(422,str(e))
