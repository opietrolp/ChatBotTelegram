import sqlite3
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config import DB_PATH

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._create_tables()
    
    # =============================================== # INICIALIZAÇÃO DO BANCO # =============================================== #
    
    def _create_tables(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS compromissos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER,
                    tipo TEXT,
                    detalhes TEXT,
                    google_event_id TEXT,
                    lembrete_enviado INTEGER DEFAULT 0,
                    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            logger.info("Banco de dados inicializado")
    
    # =============================================== # OPERAÇÕES DE CRIAÇÃO # =============================================== #
    
    def salvar_compromisso(self, usuario_id: int, tipo: str, detalhes: Dict[str, Any]) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO compromissos (usuario_id, tipo, detalhes) VALUES (?, ?, ?)",
                (usuario_id, tipo, json.dumps(detalhes, ensure_ascii=False))
            )
            compromisso_id = cursor.lastrowid
            conn.commit()
            logger.info(f"Compromisso {compromisso_id} salvo para usuário {usuario_id}")
            return compromisso_id
    
    # =============================================== # OPERAÇÕES DE CONSULTA # =============================================== #
    
    def buscar_compromisso(self, compromisso_id: int) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, usuario_id, tipo, detalhes, google_event_id, criado_em FROM compromissos WHERE id = ?",
                (compromisso_id,)
            )
            row = cursor.fetchone()
            
            if not row:
                return None
            
            return self._row_to_dict(row)
    
    def listar_compromissos(self, usuario_id: int, tipo: str = None) -> List[Dict[str, Any]]:
        query = "SELECT id, usuario_id, tipo, detalhes, google_event_id, criado_em FROM compromissos WHERE usuario_id = ?"
        params = [usuario_id]
        
        if tipo:
            query += " AND tipo = ?"
            params.append(tipo)
        
        query += " ORDER BY criado_em DESC"
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [self._row_to_dict(row) for row in rows]
    
    # =============================================== # OPERAÇÕES DE LEMBRETE # =============================================== #
    
    def buscar_compromissos_proximos(self, horas_antes: int = 24):
        """Busca compromissos que estão próximos do horário"""
        try:
            agora = datetime.now()
            limite_superior = agora + timedelta(hours=horas_antes)
            
            logger.info(f"Buscando compromissos entre {agora} e {limite_superior}")
            
            # Busca TODOS os compromissos
            query = "SELECT id, usuario_id, tipo, detalhes, google_event_id, criado_em FROM compromissos"
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(query)
                rows = cursor.fetchall()
                
                logger.info(f"Encontrados {len(rows)} compromissos no total")
                
                compromissos = []
                for i, row in enumerate(rows):
                    try:
                        compromisso = self._row_to_dict(row)
                        detalhes = compromisso['detalhes']
                        
                        # Extrai data e hora do compromisso
                        data_compromisso = next((v for k, v in detalhes.items() if "data" in k.lower()), None)
                        hora_compromisso = next((v for k, v in detalhes.items() if "hora" in k.lower()), None)
                        
                        if data_compromisso and hora_compromisso:
                            logger.info(f"Compromisso {i}: data={data_compromisso}, hora={hora_compromisso}")
                            
                            try:
                                # Converte para objeto datetime
                                if "/" in data_compromisso:
                                    dia, mes, ano = map(int, data_compromisso.split("/"))
                                    data_compromisso = f"{ano:04d}-{mes:02d}-{dia:02d}"
                                
                                datetime_compromisso = datetime.fromisoformat(f"{data_compromisso}T{hora_compromisso}")
                                
                                # Verifica se está dentro do período de lembrete
                                if agora <= datetime_compromisso <= limite_superior:
                                    compromisso['datetime_compromisso'] = datetime_compromisso
                                    compromissos.append(compromisso)
                                    logger.info(f"✅ Compromisso {compromisso['id']} adicionado aos lembretes")
                                    
                            except ValueError as e:
                                logger.warning(f"Erro ao converter data/hora do compromisso {i}: {e}")
                                continue
                        else:
                            logger.info(f"Compromisso {i}: sem data/hora válida")
                            
                    except Exception as e:
                        logger.error(f"Erro ao processar compromisso {i}: {e}")
                        continue
            
            logger.info(f"Retornando {len(compromissos)} compromissos próximos")
            return compromissos
            
        except Exception as e:
            logger.error(f"Erro geral em buscar_compromissos_proximos: {e}")
            return []

    def marcar_lembrete_enviado(self, compromisso_id: int):
        """Marca que o lembrete foi enviado para evitar repetições"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE compromissos SET lembrete_enviado = 1 WHERE id = ?",
                (compromisso_id,)
            )
            conn.commit()
    
    # =============================================== # OPERAÇÕES DE ATUALIZAÇÃO # =============================================== #
    
    def atualizar_compromisso(self, compromisso_id: int, usuario_id: int, 
                            tipo: str = None, detalhes: Dict[str, Any] = None) -> bool:
        updates = []
        params = []
        
        if tipo:
            updates.append("tipo = ?")
            params.append(tipo)
        
        if detalhes:
            updates.append("detalhes = ?")
            params.append(json.dumps(detalhes, ensure_ascii=False))
        
        if not updates:
            return False
        
        params.extend([compromisso_id, usuario_id])
        
        query = f"UPDATE compromissos SET {', '.join(updates)} WHERE id = ? AND usuario_id = ?"
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            
            success = cursor.rowcount > 0
            if success:
                logger.info(f"Compromisso {compromisso_id} atualizado para usuário {usuario_id}")
            
            return success
    
    def atualizar_google_event_id(self, compromisso_id: int, usuario_id: int, google_event_id: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE compromissos SET google_event_id = ? WHERE id = ? AND usuario_id = ?",
                (google_event_id, compromisso_id, usuario_id)
            )
            conn.commit()
            
            success = cursor.rowcount > 0
            if success:
                logger.info(f"Google event ID atualizado para compromisso {compromisso_id}")
            
            return success
    
    # =============================================== # OPERAÇÕES DE EXCLUSÃO # =============================================== #
    
    def deletar_compromisso(self, compromisso_id: int, usuario_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM compromissos WHERE id = ? AND usuario_id = ?",
                (compromisso_id, usuario_id)
            )
            conn.commit()
            
            success = cursor.rowcount > 0
            if success:
                logger.info(f"Compromisso {compromisso_id} deletado para usuário {usuario_id}")
            
            return success
    
    # =============================================== # UTILITÁRIOS INTERNOS # =============================================== #
    
    def _row_to_dict(self, row) -> Dict[str, Any]:
        try:
            detalhes = json.loads(row[3]) if row[3] else {}
        except (json.JSONDecodeError, TypeError):
            detalhes = {}
        
        for key, value in detalhes.items():
            if isinstance(value, list):
                detalhes[key] = "".join(value)
        
        return {
            "id": row[0],
            "usuario_id": row[1],
            "tipo": row[2],
            "detalhes": detalhes,
            "google_event_id": row[4],
            "criado_em": row[5]
        }

# =============================================== # INSTÂNCIA GLOBAL # =============================================== #

db = Database()