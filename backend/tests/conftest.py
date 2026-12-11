import os
import sys
from pathlib import Path

# Testlerde açılışta Ollama'ya model ısıtma isteği atılmasın
os.environ.setdefault("DEPREMHAZIR_OLLAMA_ISIT", "0")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
