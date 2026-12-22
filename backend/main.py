from typing import List
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from backend.search_engine import run_exa_search

app = FastAPI(title="Neural Lens Search API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/search")
def search(q: str = Query(..., min_length=1), num_results: int = 5):
    results = run_exa_search(query=q, num_results=num_results)
    return {"query": q, "results": results}
