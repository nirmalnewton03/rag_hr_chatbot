import os
import json
import numpy as np
import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from sentence_transformers import SentenceTransformer
import faiss
from time import time
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
from groq import Groq
from rank_bm25 import BM25Okapi
import nltk
from nltk.tokenize import word_tokenize
from sklearn.metrics.pairwise import cosine_similarity
from difflib import SequenceMatcher

# Download required NLTK data
try:
    print("jvfYLrfy")
    nltk.data.find('tokenizers/punkt')
    nltk.download('punkt_tab')
except LookupError:
    pass

# Load configuration
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

# Initialize rate limiter with configured rate limit
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(
    title="HR Chatbot API",
    version="1.0.0",
    description="""
    An AI-powered HR chatbot that answers questions based on your organization's HR policies.
    
    Features:
    * RAG (Retrieval-Augmented Generation) based responses
    * Source attribution for answers
    * Rate limiting for API protection
    * Response caching for improved performance
    
    Visit `/docs` for interactive API documentation.
    """,
    contact={
        "name": "HR Chatbot Support",
        "email": "support@example.com",  # Replace with actual support email
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    }
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time()
    response = await call_next(request)
    end_time = time()
    logging.info(
        f"Path: {request.url.path} - "
        f"Method: {request.method} - "
        f"Status: {response.status_code} - "
        f"Duration: {end_time - start_time:.3f}s"
    )
    return response

# Load indexed text chunks and FAISS index from files
with open('hr_policy_chunks.json', 'r') as f:
    chunks = json.load(f)
faiss_index = faiss.read_index('faiss_index.bin')

# Load sentence embedding model
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Tokenize for BM25
tokenized_chunks = [word_tokenize(chunk.lower()) for chunk in chunks]
bm25 = BM25Okapi(tokenized_chunks)

# Generate embeddings for chunks
embeddings = embedding_model.encode(chunks, convert_to_numpy=True)

# Initialize Groq client using API key from env variable
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

query_cache = {}

class QueryRequest(BaseModel):
    query: str

    class Config:
        schema_extra = {
            "example": {
                "query": "What is the company's work from home policy?"
            }
        }

class QueryResponse(BaseModel):
    answer: str
    sources: List[str]

    class Config:
        schema_extra = {
            "example": {
                "answer": "According to our policy, employees can work from home up to 2 days per week with manager approval...",
                "sources": [
                    "Work from Home Policy Section 2.1: Remote Work Guidelines",
                    "Employee Handbook Chapter 5: Flexible Work Arrangements"
                ]
            }
        }

def compute_cosine_scores(query_embedding, candidate_embeddings):
    return cosine_similarity(query_embedding, candidate_embeddings)[0]

def combined_re_rank(faiss_indices, query, chunks, embeddings, model, bm25, top_k=3, alpha=0.5):
    tokenized_query = word_tokenize(query.lower())
    candidate_embeddings = embeddings[np.array(faiss_indices)]

    bm25_scores_all = bm25.get_scores(tokenized_query)
    bm25_scores = [bm25_scores_all[i] for i in faiss_indices]

    query_embedding = model.encode([query])
    cos_scores = compute_cosine_scores(query_embedding, candidate_embeddings)

    bm25_norm = (np.array(bm25_scores) - np.min(bm25_scores)) / (np.ptp(bm25_scores) + 1e-8)
    cos_norm = (np.array(cos_scores) - np.min(cos_scores)) / (np.ptp(cos_scores) + 1e-8)

    combined_scores = alpha * cos_norm + (1 - alpha) * bm25_norm
    scored = sorted(zip(faiss_indices, combined_scores), key=lambda x: x[1], reverse=True)
    return scored[:top_k]

def deduplicate_results(results, chunks, similarity_threshold=0.85):
    seen = []
    unique_results = []
    for idx, score in results:
        text = chunks[idx].strip()
        if not any(SequenceMatcher(None, text, s).ratio() > similarity_threshold for s in seen):
            seen.append(text)
            unique_results.append((idx, score))
    return unique_results

def improved_combined_re_rank(faiss_indices, query, chunks, embeddings, model, bm25, top_k=3, alpha=0.5):
    results = combined_re_rank(faiss_indices, query, chunks, embeddings, model, bm25, top_k=top_k, alpha=alpha)
    unique_results = deduplicate_results(results, chunks)
    return unique_results

def get_relevant_chunks(query):
    q_emb = embedding_model.encode([query]).astype('float32')
    distances, indices = faiss_index.search(q_emb, k=5)
    final_results = improved_combined_re_rank(
        faiss_indices=indices[0],
        query=query,
        chunks=chunks,
        embeddings=embeddings,
        model=embedding_model,
        bm25=bm25,
        top_k=3,
        alpha=0.5
    )
    return [chunks[idx] for idx, _ in final_results]

def build_prompt(retrieved_chunks, user_query):
    context_text = "\n\n".join(retrieved_chunks)
    prompt = f"""You are an HR assistant. Use the following policy excerpts to answer the question clearly.\n\nPolicy excerpts:\n{context_text}\n\nQuestion: {user_query}\n\nAnswer:"""
    return prompt

def query_groq_llm(prompt, model="llama-3.3-70b-versatile"):
    try:
        if not os.getenv("GROQ_API_KEY"):
            logging.error("GROQ_API_KEY environment variable not set")
            raise ValueError("GROQ API key not configured")
            
        logging.info("Sending request to Groq LLM")
        response = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a helpful HR assistant."},
                {"role": "user", "content": prompt}
            ],
            model=model,
            timeout=30  # Add timeout to prevent hanging
        )
        
        if not response.choices:
            logging.error("Empty response from Groq LLM")
            raise ValueError("No response from language model")
            
        logging.info("Successfully received response from Groq LLM")
        return response.choices[0].message.content
        
    except Exception as e:
        logging.error(f"Error querying Groq LLM: {str(e)}")
        raise

def answer_query_with_groq(query):
    if query in query_cache:
        return query_cache[query]

    retrieved_chunks = get_relevant_chunks(query)
    prompt = build_prompt(retrieved_chunks, query)
    answer = query_groq_llm(prompt)
    query_cache[query] = answer
    return answer

@app.post(
    "/query",
    response_model=QueryResponse,
    tags=["HR Queries"],
    summary="Get answer to HR policy question",
    description="""
    Submit an HR-related question and receive an AI-generated answer based on your organization's HR policies.
    
    The response includes:
    * A detailed answer to your question
    * Source references from HR documentation
    
    Rate limit: 5 requests per minute per IP address.
    """,
    responses={
        200: {
            "description": "Successful response with answer and sources",
            "content": {
                "application/json": {
                    "example": {
                        "answer": "According to our policy, employees can work from home up to 2 days per week...",
                        "sources": ["Work from Home Policy Section 2.1", "Employee Handbook Chapter 5"]
                    }
                }
            }
        },
        400: {
            "description": "Invalid request (empty query)",
            "content": {
                "application/json": {
                    "example": {"detail": "Query cannot be empty"}
                }
            }
        },
        429: {
            "description": "Rate limit exceeded",
            "content": {
                "application/json": {
                    "example": {"detail": "Rate limit exceeded"}
                }
            }
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {"detail": "An unexpected error occurred"}
                }
            }
        }
    }
)
@limiter.limit("5/minute")  # Limit to 5 requests per minute per IP
async def query_endpoint(request: QueryRequest, req: Request):
    logging.info(f"Received query: {request.query}")
    try:
        # Validate input
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Get relevant chunks
        try:
            sources = get_relevant_chunks(request.query)
        except Exception as e:
            logging.error(f"Error retrieving relevant chunks: {str(e)}")
            raise HTTPException(status_code=500, detail="Error retrieving relevant information")
            
        # Get answer from LLM
        try:
            answer = answer_query_with_groq(request.query)
        except Exception as e:
            logging.error(f"Error getting answer from LLM: {str(e)}")
            raise HTTPException(status_code=502, detail="Error getting response from language model")
            
        logging.info("Successfully processed query")
        return QueryResponse(answer=answer, sources=sources)
        
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("Unexpected error in query endpoint")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")
