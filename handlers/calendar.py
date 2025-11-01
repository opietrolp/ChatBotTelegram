from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, CommandHandler, filters
import logging
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from datetime import datetime, timedelta

from config import SCOPES, CREDENTIALS_FILE, TOKEN_DIR, ConversationState
from handlers.base import cancelar

logger = logging.getLogger(__name__)

# =============================================== # CONFIGURAÇÃO INICIAL # =============================================== #

os.makedirs(TOKEN_DIR, exist_ok=True)

def get_token_path(user_id: int) -> str:
    return os.path.join(TOKEN_DIR, f"token_{user_id}.json")

# =============================================== # AUTENTICAÇÃO GOOGLE # =============================================== #

def carregar_credenciais(user_id: int):
    token_path = get_token_path(user_id)
    
    if not os.path.exists(token_path):
        raise FileNotFoundError(f"Token não encontrado para usuário {user_id}")
    
    creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(token_path, 'w', encoding='utf-8') as token_file:
                token_file.write(creds.to_json())
            logger.info(f"Token renovado para usuário {user_id}")
        else:
            raise Exception("Token inválido. Faça login novamente.")
    
    return creds

# =============================================== # LOGIN GOOGLE CALENDAR # =============================================== #

async def iniciar_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    try:
        flow = Flow.from_client_secrets_file(
            CREDENTIALS_FILE,
            scopes=SCOPES,
            redirect_uri='urn:ietf:wg:oauth:2.0:oob'
        )
        
        auth_url, _ = flow.authorization_url(
            prompt='consent',
            access_type='offline',
            include_granted_scopes='true'
        )
        
        context.user_data['flow'] = flow
        
        await update.message.reply_text(
            f"Conectar Google Calendar\n\n"
            f"1. [Clique aqui para autorizar]({auth_url})\n\n"
            f"2. Autorize o aplicativo\n"
            f"3. Copie o código e cole aqui\n\n"
            f"Use /cancelar para cancelar",
            parse_mode="Markdown",
            disable_web_page_preview=False
        )
        
        return ConversationState.LOGIN_CODE
        
    except Exception as e:
        logger.error(f"Erro ao iniciar login: {e}")
        await update.message.reply_text(f"Erro: {str(e)}")
        return ConversationState.END

async def processar_codigo_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    codigo = update.message.text.strip()
    
    flow = context.user_data.get('flow')
    if not flow:
        await update.message.reply_text("Nenhum login em andamento. Use /login.")
        return ConversationState.END
    
    try:
        flow.fetch_token(code=codigo)
        creds = flow.credentials
        
        token_path = get_token_path(user_id)
        with open(token_path, 'w', encoding='utf-8') as token_file:
            token_file.write(creds.to_json())
        
        await update.message.reply_text(
            "Login realizado com sucesso!\n\n"
            "Agora seus compromissos serão sincronizados com o Google Calendar automaticamente.",
            parse_mode="Markdown"
        )
        logger.info(f"Usuário {user_id} conectou Google Calendar")
        
    except Exception as e:
        logger.error(f"Erro no login Google para usuário {user_id}: {e}")
        await update.message.reply_text(
            f"Falha no login: {str(e)}\n\n"
            "Tente novamente com /login",
            parse_mode="Markdown"
        )
    
    context.user_data.pop('flow', None)
    return ConversationState.END

# =============================================== # EVENTOS GOOGLE CALENDAR # =============================================== #

async def criar_evento_google(user_id: int, titulo: str, detalhes: dict):
    try:
        creds = carregar_credenciais(user_id)
        service = build("calendar", "v3", credentials=creds)
        
        data = next((v for k, v in detalhes.items() if "data" in k.lower()), None)
        hora = next((v for k, v in detalhes.items() if "hora" in k.lower()), None)
        duracao = int(next((v for k, v in detalhes.items() if any(x in k.lower() for x in ["duração", "duracao"])), 60))
        
        if not data or not hora:
            raise ValueError("Data ou hora não encontrada nos detalhes")
        
        if "/" in data:
            dia, mes, ano = map(int, data.split("/"))
            data = f"{ano:04d}-{mes:02d}-{dia:02d}"
        
        if ":" not in hora:
            hora = f"{hora}:00"
        
        inicio = datetime.fromisoformat(f"{data}T{hora}")
        fim = inicio + timedelta(minutes=duracao)
        
        evento = {
            "summary": titulo,
            "description": "\n".join([f"{k}: {v}" for k, v in detalhes.items()]),
            "start": {"dateTime": inicio.isoformat(), "timeZone": "America/Sao_Paulo"},
            "end": {"dateTime": fim.isoformat(), "timeZone": "America/Sao_Paulo"},
        }
        
        evento_criado = service.events().insert(calendarId="primary", body=evento).execute()
        event_id = evento_criado.get("id")
        logger.info(f"Evento Google criado: {event_id} com título: {titulo}")
        
        return event_id
        
    except FileNotFoundError:
        logger.info(f"Usuário {user_id} não está logado no Google Calendar")
        return None
    except Exception as e:
        logger.error(f"Erro ao criar evento Google para usuário {user_id}: {e}")
        return None

# =============================================== # CONVERSATION HANDLERS # =============================================== #

def criar_handler_login():
    return ConversationHandler(
        entry_points=[CommandHandler("login", iniciar_login)],
        states={
            ConversationState.LOGIN_CODE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, processar_codigo_login)
            ]
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
        per_user=True
    )