# =============================================== # INICIAR BOTS # =============================================== #

import subprocess
import sys
import time
import signal
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

processos = []

def encerrar_bots(signum, frame):
    logger.info("Encerrando todos os bots...")
    for processo in processos:
        processo.terminate()
    sys.exit(0)

def main():
    signal.signal(signal.SIGINT, encerrar_bots)
    
    try:
        logger.info("Iniciando bot principal...")
        processo1 = subprocess.Popen([sys.executable, "main.py"])
        processos.append(processo1)
        
        logger.info("Iniciando bot de lembretes...")
        processo2 = subprocess.Popen([sys.executable, "lembretes.py"])
        processos.append(processo2)
        
        logger.info("Ambos os bots estão rodando. Pressione Ctrl+C para parar.")
        
        # Monitora os processos
        while True:
            for i, processo in enumerate(processos):
                if processo.poll() is not None:
                    logger.error(f"Bot {i+1} parou inesperadamente")
                    # Pode reiniciar se quiser
                    
            time.sleep(5)
            
    except KeyboardInterrupt:
        encerrar_bots(None, None)

if __name__ == "__main__":
    main()