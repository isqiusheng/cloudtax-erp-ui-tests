from functools import lru_cache
from pathlib import Path
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=32)
def load_yaml(relative_path: str):
    with (ROOT_DIR / relative_path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)
