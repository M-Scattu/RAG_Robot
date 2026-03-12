import os
from pathlib import Path

# Percorsi Base
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"

# Cartelle specifiche
KG_DIR = DATA_DIR / "kg"
VIDEOS_DIR = DATA_DIR / "videos"
OUTPUTS_DIR = BASE_DIR / "outputs"


KG_FILE_PATH = KG_DIR / "humanoid_kg.pkl" 

# API Key
GOOGLE_API_KEY = ""