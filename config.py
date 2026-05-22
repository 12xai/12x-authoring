import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the engine root directory
_env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=_env_path)


def _require(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is not set. "
            f"Add it to {_env_path}"
        )
    return value


ANTHROPIC_API_KEY = _require('ANTHROPIC_API_KEY')
OPENAI_API_KEY    = _require('OPENAI_API_KEY')
LULU_API_KEY      = os.environ.get('LULU_API_KEY')

CLAUDE_MODEL = 'claude-sonnet-4-6'

BRAND = {
    'navy': '1A1A2E',
    'gold': 'C9A961',
    'cream': 'F5F5F0',
    'dark': '2D2D2D',
    'mid': '888888',
    'font': 'Garamond',
    'body_size': 24,           # half-points (12pt)
    'section_number_size': 18, # 9pt
    'section_title_size': 26,  # 13pt
}

PUBLISHER = {
    'name': '12X Media Press',
    'website': 'whatthesongsknew.com',
    'email': 'bruce@eickelman.com.au',
    'address': 'New South Wales, Australia',
    'year': '2026',
}

BASE_DIR    = Path(__file__).parent
OUTPUT_DIR  = str(BASE_DIR / 'output')
BIO_VAULT_DIR = str(BASE_DIR / 'bio_vault')
