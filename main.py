import logging
from telegram.ext import ApplicationBuilder, CommandHandler
from handlers.appointments import criar_handler_marcacao, criar_handler_apagar, criar_handler_editar
from config import TELEGRAM_TOKEN
from handlers.base import start, mostrar_tipos, ajuda, cancelar
from handlers.appointments import listar_compromissos, criar_handler_marcacao
from handlers.calendar import criar_handler_login

# =============================================== # CONFIGURAÇÃO DE LOGGING # =============================================== #

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# =============================================== # FUNÇÃO PRINCIPAL # =============================================== #

def main():
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("tipos", mostrar_tipos))
    application.add_handler(CommandHandler("ajuda", ajuda))
    application.add_handler(CommandHandler("listar", listar_compromissos))
    application.add_handler(CommandHandler("cancelar", cancelar))
    application.add_handler(criar_handler_apagar())
    application.add_handler(criar_handler_editar())
    application.add_handler(criar_handler_marcacao())
    application.add_handler(criar_handler_login())
    
    logger.info("Bot iniciado com sucesso!")
    print("Bot está rodando... Pressione Ctrl+C para parar.")
    
    application.run_polling()

if __name__ == "__main__":
    main()