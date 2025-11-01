# =============================================== # IMPORTAÇÕES # =============================================== #

import asyncio
import logging
from datetime import datetime, timedelta
from telegram import Bot
from database.models import db
from config import TELEGRAM_BOT2

logger = logging.getLogger(__name__)

# =============================================== # CLASSE BOT LEMBRETES # =============================================== #

class BotLembretes:
    def __init__(self):
        self.bot = Bot(token=TELEGRAM_BOT2)
    
    def formatar_mensagem_lembrete(self, compromisso: dict) -> str:
        detalhes = compromisso.get('detalhes', {})
        
        titulo = next((v for k, v in detalhes.items() if any(x in k.lower() for x in ['assunto', 'título', 'nome', 'atividade'])), compromisso['tipo'])
        data = next((v for k, v in detalhes.items() if "data" in k.lower()), "Data não informada")
        hora = next((v for k, v in detalhes.items() if "hora" in k.lower()), "Hora não informada")
        local = next((v for k, v in detalhes.items() if "local" in k.lower()), "Local não informado")
        
        agora = datetime.now()
        tempo_restante = compromisso['datetime_compromisso'] - agora
        
        if tempo_restante.total_seconds() < 0:
            return None
        
        horas_restantes = int(tempo_restante.total_seconds() / 3600)
        minutos_restantes = int((tempo_restante.total_seconds() % 3600) / 60)
        
        if horas_restantes > 0:
            tempo_texto = f"{horas_restantes}h{minutos_restantes:02d}"
        else:
            tempo_texto = f"{minutos_restantes}min"
        mensagem = (
            f" *LEMBRETE DE COMPROMISSO*\n\n"
            f"• *Titulo:* {titulo}\n"
            f"• *Data:* {data}\n"
            f"• *Hora:* {hora}\n"
            f"• *Local:* {local}\n"
            f"• *Tempo restante:* {tempo_texto}\n\n"
            f"*Detalhes:*\n"
            f"Tipo: {compromisso['tipo'].capitalize()}\n"
            f"ID: #{compromisso['id']}"
        )
        return mensagem
    
    async def enviar_lembretes(self):
        try:
            logger.info("Verificando lembretes...")
            
            compromissos_proximos = db.buscar_compromissos_proximos(horas_antes=24)
            
            if not compromissos_proximos:
                logger.info("Nenhum lembrete para enviar")
                return
            
            logger.info(f"Encontrados {len(compromissos_proximos)} lembretes para enviar")
            
            for compromisso in compromissos_proximos:
                try:
                    user_id = compromisso['usuario_id']
                    mensagem = self.formatar_mensagem_lembrete(compromisso)
                    
                    if not mensagem:
                        continue
                    
                    await self.bot.send_message(
                        chat_id=user_id,
                        text=mensagem,
                        parse_mode="Markdown"
                    )
                    
                    logger.info(f"Lembrete enviado para usuário {user_id} - Compromisso #{compromisso['id']}")
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Erro ao enviar lembrete para usuário {user_id}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Erro geral no bot de lembretes: {e}")
    
    async def executar_verificacao_continua(self):
        logger.info("Bot de lembretes iniciado - Verificações a cada 30 minutos")
        
        while True:
            try:
                await self.enviar_lembretes()
            except Exception as e:
                logger.error(f"Erro na verificação contínua: {e}")
            
            await asyncio.sleep(1800)

# =============================================== # EXECUÇÃO PRINCIPAL # =============================================== #

async def main():
    bot_lembretes = BotLembretes()
    await bot_lembretes.executar_verificacao_continua()

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(main())