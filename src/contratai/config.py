import os
from pathlib import Path
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[2]  # raíz del repo
load_dotenv(ROOT/'.env')
DATA=ROOT/'data'
API_KEY=os.getenv('GEMINI_API_KEY','').strip()
MODEL=os.getenv('GEMINI_MODEL','gemini-3.8-flash')
EMBED_MODEL=os.getenv('GEMINI_EMBEDDING_MODEL','gemini-embedding-001')
