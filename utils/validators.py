# =============================================== # IMPORTAÇÕES # =============================================== #

import re
from datetime import datetime
from typing import Tuple

# =============================================== # VALIDAÇÃO DE DATAS # =============================================== #

def validar_data(data: str) -> Tuple[bool, str]:
    if not re.match(r"^\d{2}/\d{2}/\d{4}$", data):
        return False, "Formato de data inválido. Use DD/MM/AAAA."
    
    try:
        dia, mes, ano = map(int, data.split("/"))
        data_obj = datetime(ano, mes, dia)
        
        if data_obj.date() < datetime.now().date():
            return False, "A data já passou."
        
        if ano > 2100:
            return False, "Ano inválido (até 2100)."
        
        return True, ""
    except ValueError:
        return False, "Data inválida."

# =============================================== # VALIDAÇÃO DE HORAS # =============================================== #

def validar_hora(hora: str) -> Tuple[bool, str]:
    if not re.match(r"^\d{2}:\d{2}$", hora):
        return False, "Formato de hora inválido. Use HH:MM."
    
    try:
        hh, mm = map(int, hora.split(":"))
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            return False, "Hora inválida. Entre 00:00 e 23:59."
        return True, ""
    except ValueError:
        return False, "Hora inválida."

# =============================================== # VALIDAÇÃO DE TEXTOS # =============================================== #

def validar_texto(texto: str, campo: str, max_length: int = 200) -> Tuple[bool, str]:
    if not texto.strip():
        return False, "Texto não pode ficar vazio."
    
    if not re.search(r"[A-Za-zÀ-ÿ]", texto):
        return False, f"{campo} deve conter letras."
    
    if len(texto) > max_length:
        return False, f"Texto muito longo. Máx {max_length} caracteres."
    
    return True, ""

# =============================================== # VALIDAÇÃO DE DURAÇÃO # =============================================== #

def validar_duracao(duracao: str) -> Tuple[bool, str]:
    try:
        valor = float(duracao)
        if valor <= 0:
            return False, "Duração deve ser maior que zero."
        return True, ""
    except ValueError:
        return False, "Duração inválida. Informe um número."

# =============================================== # VALIDAÇÃO DE RESPOSTAS # =============================================== #

def validar_resposta(pergunta: str, resposta: str) -> Tuple[bool, str]:
    resposta = resposta.strip()
    pergunta_lower = pergunta.lower()
    
    if not resposta:
        return False, "Resposta não pode ficar vazia."
    
    if "data" in pergunta_lower:
        return validar_data(resposta)
    elif "hora" in pergunta_lower:
        return validar_hora(resposta)
    elif any(x in pergunta_lower for x in ["assunto", "título", "titulo", "motivo", "nome", "empresa", "cargo", "atividade", "disciplina", "destino", "artista", "filme", "peça", "espetáculo", "festival", "exposição", "feira", "congresso", "simpósio", "chef", "instrutor", "palestrante", "médico", "dentista", "psicólogo", "nutricionista", "fisioterapeuta", "massagista", "barbeiro", "profissional", "professor", "personal", "aniversariante", "noivos", "formando", "empresa", "entrevistador", "clínica", "hospital", "academia", "estúdio", "teatro", "cinema", "restaurante", "shopping", "supermercado", "farmácia", "banco", "correios", "lavanderia", "barbearia", "salão", "spa", "igreja", "instituição", "livro", "material"]):
        return validar_texto(resposta, "Este campo", 200)
    elif "duração" in pergunta_lower or "duracao" in pergunta_lower or "minutos" in pergunta_lower:
        return validar_duracao(resposta)
    elif any(x in pergunta_lower for x in ["local", "participante", "participantes", "observa", "responsável", "responsavel", "endereço", "plataforma", "companhia", "presente", "lista", "material", "equipamento", "documentos", "produtos", "ingredientes", "restrições", "temas", "exames", "dieta", "objetivo", "treino", "percurso", "distância", "uniforme", "classificação", "ingresso", "programação", "culinária", "comida", "orçamento", "lojas", "receita", "serviço", "preferências", "áreas", "tratamentos", "tarefa", "tópicos", "etapas", "produtos", "peças", "número", "preço", "condição", "requisitos", "participação", "metas", "tema"]):
        if len(resposta) > 300:
            return False, "Resposta muito longa. Máx 300 caracteres."
        return True, ""
    elif len(resposta) > 300:
        return False, "Resposta muito longa. Resuma."
    
    return True, ""