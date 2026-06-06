import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "novel_os.db")

WORDS_PER_CHAPTER_DEFAULT = 1500
DEFAULT_VOLUMES_COUNT = 3
DEFAULT_CHAPTERS_PER_VOLUME = 3
MAX_REVISION_ROUNDS = 1