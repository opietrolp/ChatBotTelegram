from telegram import Update
from telegram.ext import ContextTypes
import logging

from utils.formatters import formatar_tipos_compromissos
from templates.questions import perguntas_por_tipo

logger = logging.getLogger(__name__)

# =============================================== # COMANDOS INICIAIS # =============================================== #

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    
    mensagem = (
        f"Olá, {user.first_name}! Eu sou seu *Assistente de Compromissos*.\n\n"
        "*Como usar:*\n"
        "• Digite `marque <tipo>` para criar um compromisso\n"
        "• Exemplo: `marque reunião` ou `marque prova`\n\n"
        "*Comandos disponíveis:*\n"
        "`/listar` - Ver todos os compromissos\n"
        "`/listar <tipo>` - Filtrar por tipo\n"
        "`/editar <id>` - Editar um compromisso\n"
        "`/apagar <id>` - Remover um compromisso\n"
        "`/tipos` - Tipos de compromissos\n"
        "`/login` - Conectar Google Calendar\n"
        "`/cancelar` - Cancelar ação atual\n\n"
        "*Dica:* Use /tipos para ver todas as opções!"
    )
    
    await update.message.reply_text(mensagem, parse_mode="Markdown")
    logger.info(f"Usuário {user_id} usou /start")

# =============================================== # COMANDOS DE CONSULTA # =============================================== #

async def mostrar_tipos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    mensagem = formatar_tipos_compromissos(perguntas_por_tipo)
    await update.message.reply_text(mensagem, parse_mode="Markdown")
    logger.info(f"Usuário {user_id} usou /tipos")

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mensagem = (
        "*Ajuda - Assistente de Compromissos*\n\n"
        "*Para marcar um compromisso:*\n"
        "Digite `marque <tipo>`\n"
        "Exemplo: `marque reunião`\n\n"
        "*Para ver compromissos:*\n"
        "`/listar` - Todos os compromissos\n"
        "`/listar reunião` - Apenas reuniões\n\n"
        "*Para editar:*\n"
        "`/editar 5` - Editar compromisso #5\n\n"
        "*Para apagar:*\n"
        "`/apagar 5` - Apagar compromisso #5\n\n"
        "*Google Calendar:*\n"
        "`/login` - Conectar sua conta\n\n"
        "*Para cancelar:*\n"
        "`/cancelar` - Cancela ação atual\n\n"
        "Use /tipos para ver todos os tipos disponíveis!"
    )
    
    await update.message.reply_text(mensagem, parse_mode="Markdown")
    logger.info(f"Usuário {update.effective_user.id} usou /ajuda")

# =============================================== # CONTROLE DE CONVERSAÇÃO # =============================================== #

async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    
    await update.message.reply_text(
        "Operação cancelada. Use /start para ver os comandos disponíveis.",
        parse_mode="Markdown"
    )
    logger.info(f"Usuário {update.effective_user.id} cancelou operação")
    
    from config import ConversationState
    return ConversationState.END