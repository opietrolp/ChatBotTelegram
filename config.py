import os
from dotenv import load_dotenv
from enum import IntEnum

load_dotenv()

# =============================================== # ESTADOS DA CONVERSAÇÃO # =============================================== #

class ConversationState(IntEnum):
    PERGUNTAS = 0
    EDIT_CHOOSE = 1
    EDIT_VALUE = 2
    CONFIRM_DELETE = 3
    ESCOLHER_CAMPO = 4
    ALTERAR_CAMPO = 5
    LOGIN_CODE = 6
    END = -1

# =============================================== # CONFIGURAÇÕES DO TELEGRAM # =============================================== #

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_BOT2 = os.getenv("TELEGRAM_TOKEN2")  


# =============================================== # CONFIGURAÇÕES GOOGLE CALENDAR # =============================================== #

SCOPES = ["https://www.googleapis.com/auth/calendar"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_DIR = "tokens"

# =============================================== # CONFIGURAÇÕES DO BANCO DE DADOS # =============================================== #

DB_PATH = "compromissos.db"