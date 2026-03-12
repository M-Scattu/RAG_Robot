import os
import sys

# 1. SETUP PATH: Assicura che Python veda i moduli nella ROOT e in src
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(current_dir, "..")) # Sale alla cartella principale (ROOT)

# Inseriamo la ROOT nel path per poter importare 'config'
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

# Inseriamo anche src per i moduli locali (come processor)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# 2. IMPORT NUOVI
from config import settings
from config.scenarios import SCENARIOS
from processor import Processor 

def main():
    print("--- AVVIO SISTEMA NEURO-SIMBOLICO ---")

    # A. Caricamento Scenario (aggiunto nuovo scenario)
    scenario_name = "humanoid_test" 
    
    current_scenario = SCENARIOS.get(scenario_name)
    
    if not current_scenario:
        print(f"[ERRORE] Scenario '{scenario_name}' non trovato in config/scenarios.py")
        return

    print(f"[INFO] Scenario Caricato: {current_scenario['name']}")

    # B. Verifica Video
    video_name1 = "robot_video.mp4"
    video_name2 = "robot_video_vecchio.mp4"
    video_name3 = "robot_arm.mp4"

    video_filename = video_name3 # Cambia il video in analisi
    video_path = settings.VIDEOS_DIR / video_filename

    if not os.path.exists(video_path):
        print(f"[ERRORE] Video non trovato in: {video_path}")
        print(f"         Controlla che la cartella sia: {settings.VIDEOS_DIR}")
        return

    # C. Avvio Processore
    try:
        engine = Processor(
            api_key=settings.GOOGLE_API_KEY,
            scenario_config=current_scenario,
            output_dir=settings.OUTPUTS_DIR
        )
        
        # Avvia l'analisi
        engine.process_video(
            str(video_path), 
            duration_window=2.0, # analizza clip di X secondi
            skip_seconds=2.0     # avanza di X secondi alla volta
        )

    except Exception as e:
        print(f"[CRASH] Errore imprevisto: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()