import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from rag_engine import load_and_index_data, get_answer

load_dotenv()

app = FastAPI(title="Aachari AI Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("Loading data from Supabase...")
vectordb = load_and_index_data()
print("AI Assistant Ready!")


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
    sources: list


@app.get("/")
def home():
    return {"status": "running", "message": "Aachari AI Assistant"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    try:
        answer, sources = get_answer(vectordb, req.message)
        return ChatResponse(response=answer, sources=sources)
    except Exception as e:
        print("CHAT ERROR:", repr(e))   # ← idha add pannunga
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/refresh")
def refresh_data():
    global vectordb
    vectordb = load_and_index_data()
    return {"message": "Data refreshed successfully"}


@app.get("/debug")
def debug():
    docs = vectordb.similarity_search("onion export", k=2)
    return {
        "count": len(docs),
        "sample": docs[0].page_content[:300] if docs else "No docs"
    }