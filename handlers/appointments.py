from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, CommandHandler, filters
import logging
from datetime import timedelta
from datetime import datetime
from handlers.calendar import carregar_credenciais
from googleapiclient.discovery import build
from config import ConversationState
from database.models import db
from utils.validators import validar_resposta
from utils.formatters import formatar_compromisso, formatar_lista_compromissos, parse_data_hora
from templates.questions import perguntas_por_tipo
from handlers.calendar import criar_evento_google
from handlers.base import cancelar

logger = logging.getLogger(__name__)

# =============================================================================
# COMPROMISSOS - LISTAGEM
# =============================================================================

async def listar_compromissos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    args = context.args or []
    
    tipo_filtro = " ".join(args).lower() if args else None
    compromissos = db.listar_compromissos(user_id, tipo_filtro)
    
    if not compromissos:
        if tipo_filtro:
            mensagem = f"Nenhum compromisso do tipo *{tipo_filtro}* encontrado."
        else:
            mensagem = "Você ainda não tem compromissos. Use `marque <tipo>` para criar um!"
        await update.message.reply_text(mensagem, parse_mode="Markdown")
        return
    
    if len(compromissos) > 3:
        mensagem = formatar_lista_compromissos(compromissos)
        await update.message.reply_text(mensagem, parse_mode="Markdown")
    else:
        for compromisso in compromissos:
            mensagem = formatar_compromisso(compromisso)
            await update.message.reply_text(mensagem, parse_mode="Markdown")
    
    logger.info(f"Usuário {user_id} listou {len(compromissos)} compromissos")

# =============================================================================
# COMPROMISSOS - MARCAÇÃO
# =============================================================================

async def iniciar_marcacao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = update.message.text.lower()
    user_id = update.effective_user.id
    
    tipo_encontrado = None
    for tipo in perguntas_por_tipo.keys():
        if tipo in texto:
            tipo_encontrado = tipo
            break
    
    if not tipo_encontrado:
        tipo_encontrado = "outro"
    
    context.user_data.update({
        'tipo': tipo_encontrado,
        'perguntas': perguntas_por_tipo[tipo_encontrado].copy(),
        'respostas': {},
        'etapa': 0
    })
    
    primeira_pergunta = context.user_data['perguntas'][0]
    
    await update.message.reply_text(
        f"Iniciando cadastro de *{tipo_encontrado}*.\n\n"
        f"*{primeira_pergunta}*\n\n"
        "Use /cancelar a qualquer momento para parar.",
        parse_mode="Markdown"
    )
    
    logger.info(f"Usuário {user_id} iniciou cadastro de {tipo_encontrado}")
    return ConversationState.PERGUNTAS

async def processar_resposta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    resposta = update.message.text.strip()
    
    if 'perguntas' not in context.user_data:
        logger.error(f"User data incompleto para usuário {user_id}: {context.user_data}")
        await update.message.reply_text(
            "Sessão expirada ou dados corrompidos. Por favor, inicie o cadastro novamente.",
            parse_mode="Markdown"
        )
        context.user_data.clear()
        return ConversationState.END
    
    perguntas = context.user_data['perguntas']
    respostas = context.user_data['respostas']
    tipo = context.user_data['tipo']
    etapa_atual = context.user_data.get('etapa', 0)
    
    if etapa_atual >= len(perguntas):
        logger.error(f"Etapa {etapa_atual} fora do range para usuário {user_id}")
        await update.message.reply_text(
            "Erro no fluxo de perguntas. Reiniciando...",
            parse_mode="Markdown"
        )
        context.user_data.clear()
        return ConversationState.END
    
    pergunta_atual = perguntas[etapa_atual]
    resposta_processada = parse_data_hora(pergunta_atual, resposta)
    valido, erro = validar_resposta(pergunta_atual, resposta_processada)
    
    if not valido:
        await update.message.reply_text(
            f"*Resposta inválida:* {erro}\n\n"
            f"*{pergunta_atual}*",
            parse_mode="Markdown"
        )
        return ConversationState.PERGUNTAS
    
    respostas[pergunta_atual] = resposta_processada
    etapa_atual += 1
    context.user_data['etapa'] = etapa_atual
    
    if etapa_atual < len(perguntas):
        proxima_pergunta = perguntas[etapa_atual]
        await update.message.reply_text(
            f"Resposta salva!\n\n"
            f"*{proxima_pergunta}*",
            parse_mode="Markdown"
        )
        return ConversationState.PERGUNTAS
    
    try:
        compromisso_id = db.salvar_compromisso(user_id, tipo, respostas)
        
        evento_google_id = None
        try:
            evento_google_id = await criar_evento_google(user_id, tipo, respostas)
            if evento_google_id:
                db.atualizar_google_event_id(compromisso_id, user_id, evento_google_id)
        except Exception as e:
            logger.warning(f"Falha ao criar evento Google para usuário {user_id}: {e}")
        
        if evento_google_id:
            mensagem = (
                f"*{tipo.capitalize()}* registrado com sucesso! \\#`{compromisso_id}`\n\n"
                f"*Sincronizado com Google Calendar*"
            )
        else:
            mensagem = (
                f"*{tipo.capitalize()}* registrado localmente! \\#`{compromisso_id}`\n\n"
                f"*Dica:* Use `/login` para conectar ao Google Calendar"
            )
        
        await update.message.reply_text(mensagem, parse_mode="Markdown")
        logger.info(f"Usuário {user_id} criou compromisso {compromisso_id}")
        
    except Exception as e:
        logger.error(f"Erro ao salvar compromisso para usuário {user_id}: {e}")
        await update.message.reply_text(
            "Erro ao salvar compromisso. Tente novamente.",
            parse_mode="Markdown"
        )
    
    context.user_data.clear()
    return ConversationState.END

# =============================================================================
# COMPROMISSOS - EXCLUSÃO
# =============================================================================

async def apagar_compromisso(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    args = context.args or []
    
    if not args:
        await update.message.reply_text("Use: `/apagar <id>`\nEx: `/apagar 1`", parse_mode="Markdown")
        return ConversationState.END
    
    try:
        compromisso_id = int(args[0])
    except ValueError:
        await update.message.reply_text("ID inválido. Use um número.")
        return ConversationState.END
    
    compromisso = db.buscar_compromisso(compromisso_id)
    
    if not compromisso or compromisso['usuario_id'] != user_id:
        await update.message.reply_text(f"Compromisso #{compromisso_id} não encontrado.")
        return ConversationState.END
    
    mensagem = formatar_compromisso(compromisso)
    await update.message.reply_text(
        f"*Apagar este compromisso?*\n\n{mensagem}\n\n"
        f"*Esta ação não pode ser desfeita!*\n\n"
        f"Digite *SIM* para confirmar ou *NÃO* para cancelar:",
        parse_mode="Markdown"
    )
    
    context.user_data['aguardando_confirmacao_apagar'] = compromisso_id
    return ConversationState.CONFIRM_DELETE

async def processar_confirmacao_apagar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('aguardando_confirmacao_apagar'):
        return ConversationState.END
    
    resposta = update.message.text.strip().lower()
    user_id = update.effective_user.id
    compromisso_id = context.user_data['aguardando_confirmacao_apagar']
    
    if resposta not in ['sim', 's', 'yes', 'y']:
        await update.message.reply_text("Operação cancelada.")
        context.user_data.clear()
        return ConversationState.END
    
    compromisso = db.buscar_compromisso(compromisso_id)
    google_event_id = compromisso.get('google_event_id') if compromisso else None
    
    sucesso_db = db.deletar_compromisso(compromisso_id, user_id)
    
    sucesso_google = True
    if google_event_id:
        try:
            creds = carregar_credenciais(user_id)
            service = build("calendar", "v3", credentials=creds)
            
            service.events().delete(
                calendarId="primary",
                eventId=google_event_id
            ).execute()
            
            logger.info(f"Evento Google {google_event_id} deletado")
            sucesso_google = True
            
        except Exception as e:
            logger.error(f"Erro ao apagar do Google Calendar: {e}")
            sucesso_google = False
    
    if sucesso_db:
        if google_event_id and sucesso_google:
            mensagem = f"Compromisso *#{compromisso_id}* apagado do Telegram e Google Calendar!"
        elif google_event_id and not sucesso_google:
            mensagem = f"Compromisso *#{compromisso_id}* apagado do Telegram, mas não do Google Calendar."
        else:
            mensagem = f"Compromisso *#{compromisso_id}* apagado com sucesso!"
    else:
        mensagem = "Erro ao apagar compromisso."
    
    await update.message.reply_text(mensagem, parse_mode="Markdown")
    logger.info(f"Usuário {user_id} apagou compromisso {compromisso_id}")
    context.user_data.clear()
    
    return ConversationState.END

# =============================================================================
# COMPROMISSOS - EDIÇÃO
# =============================================================================

async def editar_compromisso(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    args = context.args or []
    
    if not args:
        await update.message.reply_text("Use: `/editar <id>`\nEx: `/editar 1`", parse_mode="Markdown")
        return ConversationState.END
    
    try:
        compromisso_id = int(args[0])
    except ValueError:
        await update.message.reply_text("ID inválido. Use um número.")
        return ConversationState.END
    
    compromisso = db.buscar_compromisso(compromisso_id)
    
    if not compromisso or compromisso['usuario_id'] != user_id:
        await update.message.reply_text(f"Compromisso #{compromisso_id} não encontrado.")
        return ConversationState.END
    
    mensagem = formatar_compromisso(compromisso)
    await update.message.reply_text(
        f"*Editando Compromisso:*\n\n{mensagem}",
        parse_mode="Markdown"
    )
    
    campos = list(compromisso['detalhes'].keys())
    menu_campos = "\n".join([f"`{i+1}.` *{campo}*" for i, campo in enumerate(campos)])
    
    await update.message.reply_text(
        f"*Campos disponíveis para edição:*\n\n{menu_campos}\n\n"
        f"*Digite o número do campo que deseja editar:*",
        parse_mode="Markdown"
    )
    
    context.user_data['editando_compromisso'] = {
        'id': compromisso_id,
        'tipo': compromisso['tipo'],
        'detalhes': compromisso['detalhes'].copy(),
        'google_event_id': compromisso.get('google_event_id')
    }
    context.user_data['campos_disponiveis'] = campos
    context.user_data['campo_selecionado'] = None
    context.user_data['campos_editados'] = []
    
    return ConversationState.ESCOLHER_CAMPO

async def escolher_campo_edicao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    texto = update.message.text.strip()
    
    if texto.lower() in ['finalizar', 'fim', 'pronto', 'salvar']:
        return await finalizar_edicao(update, context)
    
    try:
        numero_campo = int(texto)
    except ValueError:
        await update.message.reply_text("Por favor, digite um número válido ou 'finalizar'.")
        return ConversationState.ESCOLHER_CAMPO
    
    campos = context.user_data.get('campos_disponiveis', [])
    
    if numero_campo < 1 or numero_campo > len(campos):
        await update.message.reply_text(f"Número inválido. Escolha entre 1 e {len(campos)}.")
        return ConversationState.ESCOLHER_CAMPO
    
    campo_selecionado = campos[numero_campo - 1]
    context.user_data['campo_selecionado'] = campo_selecionado
    
    valor_atual = context.user_data['editando_compromisso']['detalhes'][campo_selecionado]
    
    await update.message.reply_text(
        f"Editando campo: *{campo_selecionado}*\n\n"
        f"Valor atual: `{valor_atual}`\n\n"
        f"Digite o novo valor:",
        parse_mode="Markdown"
    )
    
    return ConversationState.EDIT_VALUE

async def processar_edicao_campo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    novo_valor = update.message.text.strip()
    campo_selecionado = context.user_data.get('campo_selecionado')
    
    if not campo_selecionado:
        await update.message.reply_text("Erro: nenhum campo selecionado.")
        return ConversationState.END
    
    valido, erro = validar_resposta(campo_selecionado, novo_valor)
    if not valido:
        await update.message.reply_text(f"{erro}\n\nDigite novamente:")
        return ConversationState.EDIT_VALUE
    
    valor_antigo = context.user_data['editando_compromisso']['detalhes'][campo_selecionado]
    context.user_data['editando_compromisso']['detalhes'][campo_selecionado] = novo_valor
    
    if campo_selecionado not in context.user_data['campos_editados']:
        context.user_data['campos_editados'].append(campo_selecionado)
    
    await update.message.reply_text(f"*{campo_selecionado}* atualizado: `{valor_antigo}` → `{novo_valor}`", parse_mode="Markdown")
    
    return await perguntar_outro_campo(update, context)

async def perguntar_outro_campo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    campos_restantes = [
        campo for campo in context.user_data['campos_disponiveis'] 
        if campo != context.user_data.get('campo_selecionado')
    ]
    
    if not campos_restantes:
        await update.message.reply_text("Todos os campos foram revisados!")
        return await finalizar_edicao(update, context)
    
    menu_campos = "\n".join([f"`{i+1}.` *{campo}*" for i, campo in enumerate(campos_restantes)])
    
    await update.message.reply_text(
        f"*Campos disponíveis para edição:*\n\n{menu_campos}\n\n"
        f"*Digite o número do próximo campo ou 'finalizar' para salvar:*",
        parse_mode="Markdown"
    )
    
    context.user_data['campos_disponiveis'] = campos_restantes
    context.user_data['campo_selecionado'] = None
    
    return ConversationState.ESCOLHER_CAMPO

async def finalizar_edicao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    dados = context.user_data['editando_compromisso']
    campos_editados = context.user_data.get('campos_editados', [])
    
    sucesso_db = db.atualizar_compromisso(
        dados['id'], user_id, dados['tipo'], dados['detalhes']
    )
    
    sucesso_google = True
    if dados['google_event_id']:
        try:
            creds = carregar_credenciais(user_id)
            service = build("calendar", "v3", credentials=creds)
            
            detalhes = dados['detalhes']
            data = next((v for k, v in detalhes.items() if "data" in k.lower()), None)
            hora = next((v for k, v in detalhes.items() if "hora" in k.lower()), None)
            duracao = int(next((v for k, v in detalhes.items() if any(x in k.lower() for x in ["duração", "duracao"])), 60))
            
            if data and hora:
                if "/" in data:
                    dia, mes, ano = map(int, data.split("/"))
                    data = f"{ano:04d}-{mes:02d}-{dia:02d}"
                
                inicio = datetime.fromisoformat(f"{data}T{hora}")
                fim = inicio + timedelta(minutes=duracao)
                
                evento = {
                    "summary": list(dados['detalhes'].values())[0],
                    "description": "\n".join([f"{k}: {v}" for k, v in detalhes.items()]),
                    "start": {
                        "dateTime": inicio.isoformat(),
                        "timeZone": "America/Sao_Paulo"
                    },
                    "end": {
                        "dateTime": fim.isoformat(),
                        "timeZone": "America/Sao_Paulo"
                    },
                }
                
                service.events().update(
                    calendarId="primary",
                    eventId=dados['google_event_id'],
                    body=evento
                ).execute()
                
                logger.info(f"Evento Google {dados['google_event_id']} atualizado")
                sucesso_google = True
        
        except Exception as e:
            logger.error(f"Erro ao atualizar no Google Calendar: {e}")
            sucesso_google = False
    
    if sucesso_db:
        if dados['google_event_id'] and sucesso_google:
            mensagem = (
                f"Compromisso *#{dados['id']}* atualizado com sucesso!\n\n"
                f"*Campos modificados:* {len(campos_editados)}\n"
                f"*Sincronizado com Google Calendar*"
            )
        elif dados['google_event_id'] and not sucesso_google:
            mensagem = (
                f"Compromisso *#{dados['id']}* atualizado localmente!\n\n"
                f"*Campos modificados:* {len(campos_editados)}\n"
                f"*Não foi possível sincronizar com Google Calendar*"
            )
        else:
            mensagem = (
                f"Compromisso *#{dados['id']}* atualizado com sucesso!\n\n"
                f"*Campos modificados:* {len(campos_editados)}"
            )
    else:
        mensagem = "Erro ao atualizar compromisso."
    
    await update.message.reply_text(mensagem, parse_mode="Markdown")
    
    if campos_editados:
        resumo = "\n".join([f"• *{campo}*" for campo in campos_editados])
        await update.message.reply_text(
            f"*Resumo das alterações:*\n\n{resumo}",
            parse_mode="Markdown"
        )
    
    logger.info(f"Usuário {user_id} editou compromisso {dados['id']} - Campos: {campos_editados}")
    context.user_data.clear()
    
    return ConversationState.END

# =============================================== # CONVERSATION HANDLERS # =============================================== #

def criar_handler_marcacao():
    return ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.TEXT & filters.Regex(r'^(marque|agendar|marcar)'),
                iniciar_marcacao
            )
        ],
        states={
            ConversationState.PERGUNTAS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, processar_resposta)
            ]
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
        per_user=True
    )

def criar_handler_apagar():
    return ConversationHandler(
        entry_points=[CommandHandler("apagar", apagar_compromisso)],
        states={
            ConversationState.CONFIRM_DELETE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, processar_confirmacao_apagar)
            ]
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
        per_user=True,
        per_chat=True
    )

def criar_handler_editar():
    return ConversationHandler(
        entry_points=[CommandHandler("editar", editar_compromisso)],
        states={
            ConversationState.ESCOLHER_CAMPO: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, escolher_campo_edicao)
            ],
            ConversationState.EDIT_VALUE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, processar_edicao_campo)
            ]
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
        per_user=True,
        per_chat=True
    )