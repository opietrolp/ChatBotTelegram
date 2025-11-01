# =============================================== # IMPORTAÇÕES # =============================================== #

from typing import Dict, Any
from datetime import datetime, timedelta
import re

# =============================================== # FORMATAÇÃO DE COMPROMISSOS # =============================================== #

def formatar_compromisso(compromisso: Dict[str, Any]) -> str:
    lines = []
    lines.append(f"Compromisso #{compromisso['id']} — {compromisso['tipo'].capitalize()}")
    
    if compromisso.get("criado_em"):
        lines.append(f"Criado em: {compromisso['criado_em']}")
    
    lines.append("──────────")
    
    detalhes = compromisso.get("detalhes", {})
    if not detalhes:
        lines.append("Sem detalhes")
    else:
        for chave, valor in detalhes.items():
            valor_seguro = str(valor).replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
            chave_formatada = chave.replace('_', ' ').title()
            lines.append(f"{chave_formatada}: {valor_seguro}")
    
    if compromisso.get("google_event_id"):
        lines.append(f"Sincronizado com Google Calendar")
    
    return "\n".join(lines)

def formatar_lista_compromissos(compromissos: list) -> str:
    if not compromissos:
        return "Nenhum compromisso encontrado."
    
    mensagem = ["Seus Compromissos:\n"]
    
    for comp in compromissos:
        data_str = next((v for k, v in comp['detalhes'].items() if 'data' in k.lower()), 'Data não informada')
        titulo = next((v for k, v in comp['detalhes'].items() if any(x in k.lower() for x in ['assunto', 'título', 'nome', 'atividade'])), comp['tipo'])
        
        mensagem.append(f"#{comp['id']} - {titulo}")
        mensagem.append(f"   {data_str} | {comp['tipo'].capitalize()}")
        mensagem.append("")
    
    mensagem.append("Use /editar <id> ou /apagar <id> para gerenciar")
    return "\n".join(mensagem)

# =============================================== # FORMATAÇÃO DE TIPOS # =============================================== #

def formatar_tipos_compromissos(perguntas_por_tipo: dict) -> str:
    categorias = {
        "Acadêmico": ["reunião", "prova", "palestra", "workshop", "seminário", "curso", "aula", "apresentação", "formatura"],
        "Profissional": ["entrevista", "reunião", "conferência", "treinamento", "projeto", "trabalho", "apresentação trabalho"],
        "Saúde": ["consulta médica", "consulta dentária", "exame", "vacinação", "fisioterapia", "psicólogo", "nutricionista", "massagem", "spa"],
        "Esportes": ["academia", "yoga", "natação", "corrida", "ciclismo", "futebol", "vôlei", "tênis"],
        "Social": ["evento", "aniversário", "casamento", "show", "cinema", "teatro", "musical", "festival", "exposição", "feira"],
        "Alimentação": ["almoço negócios", "jantar", "café", "happy hour", "churrasco", "degustação", "workshop culinária"],
        "Serviços": ["banco", "correios", "lavanderia", "barbearia", "salão de beleza", "manicure", "pedicure", "farmácia", "supermercado", "shopping"],
        "Familiar": ["reunião familiar", "compromisso familiar", "visita", "encontro", "reunião pais", "festinha escola"],
        "Pessoal": ["passeio", "leitura", "escrita", "meditação", "organização", "limpeza", "compra", "venda", "doação"],
        "Outros": ["viagem", "voluntariado", "igreja", "conserto", "instalação", "entrega", "retirada", "outro"]
    }
    
    mensagem = ["Tipos de Compromissos Disponíveis:\n"]
    
    for categoria, tipos in categorias.items():
        mensagem.append(f"{categoria}:")
        tipos_existentes = [t for t in tipos if t in perguntas_por_tipo]
        if tipos_existentes:
            mensagem.append(" • " + ", ".join([f"`{t}`" for t in tipos_existentes]))
        mensagem.append("")
    
    mensagem.append("Digite `marque <tipo>` para começar")
    return "\n".join(mensagem)

# =============================================== # PROCESSAMENTO DE DATAS E HORAS # =============================================== #

def parse_data_hora(pergunta: str, resposta: str) -> str:
    resposta = resposta.strip().lower()
    hoje = datetime.now()
    
    dias_semana = {
        "segunda-feira": 0, "segunda": 0,
        "terca-feira": 1, "terça-feira": 1, "terça": 1, "terca": 1,
        "quarta-feira": 2, "quarta": 2,
        "quinta-feira": 3, "quinta": 3,
        "sexta-feira": 4, "sexta": 4,
        "sábado": 5, "sabado": 5,
        "domingo": 6
    }
    
    if "data" in pergunta.lower():
        if resposta == "hoje":
            return hoje.strftime("%d/%m/%Y")
        elif resposta in ["amanhã", "amanha"]:
            return (hoje + timedelta(days=1)).strftime("%d/%m/%Y")
        elif resposta in dias_semana:
            dia_alvo = dias_semana[resposta]
            dia_atual = hoje.weekday()
            dias_para_adicionar = (dia_alvo - dia_atual + 7) % 7
            dias_para_adicionar = dias_para_adicionar if dias_para_adicionar != 0 else 7
            return (hoje + timedelta(days=dias_para_adicionar)).strftime("%d/%m/%Y")
        
        match_dia = re.match(r"dia[ ]+(\d{1,2})$", resposta)
        if match_dia:
            dia = int(match_dia.group(1))
            ano, mes = hoje.year, hoje.month
            try:
                data_obj = datetime(ano, mes, dia)
                if data_obj.date() < hoje.date():
                    mes += 1
                    if mes > 12:
                        mes = 1
                        ano += 1
                    data_obj = datetime(ano, mes, dia)
                return data_obj.strftime("%d/%m/%Y")
            except ValueError:
                return resposta
        
        match_data = re.match(r"^(\d{1,2})[\/\-](\d{1,2})(?:[\/\-](\d{2,4}))?$", resposta)
        if match_data:
            dia = int(match_data.group(1))
            mes = int(match_data.group(2))
            ano = match_data.group(3)
            
            if ano:
                ano = int(ano)
                if ano < 100:
                    ano += 2000
            else:
                ano = hoje.year
            
            try:
                data_obj = datetime(ano, mes, dia)
                if data_obj.date() < hoje.date():
                    data_obj = datetime(ano + 1, mes, dia)
                return data_obj.strftime("%d/%m/%Y")
            except ValueError:
                return resposta
    
    elif "hora" in pergunta.lower():
        if resposta in ["meio-dia", "meio dia", "meiodia"]:
            return "12:00"
        elif resposta in ["meia-noite", "meia noite", "meianoite"]:
            return "00:00"
        
        match_hora = re.match(r"hora[ ]+(\d{1,2})(?::?(\d{2}))?$", resposta)
        if match_hora:
            hora = int(match_hora.group(1))
            minuto = int(match_hora.group(2)) if match_hora.group(2) else 0
            if 0 <= hora <= 23 and 0 <= minuto <= 59:
                return f"{hora:02d}:{minuto:02d}"
        
        match_hora2 = re.match(r"^(\d{1,2})[:hH](\d{2})$", resposta)
        if match_hora2:
            hora = int(match_hora2.group(1))
            minuto = int(match_hora2.group(2))
            if 0 <= hora <= 23 and 0 <= minuto <= 59:
                return f"{hora:02d}:{minuto:02d}"
    
    return resposta