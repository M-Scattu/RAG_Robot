import cv2
import os
import time
from modules.vision import VisionSystem
from modules.brain import Brain

class Processor:
    def __init__(self, api_key, scenario_config, output_dir):
        """
        Inizializza il motore di elaborazione.
        """
        self.output_dir = output_dir
        self.config = scenario_config
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # Inizializzazione moduli interni
        self.vision = VisionSystem(api_key=api_key)
        self.brain = Brain(api_key=api_key, scenario_config=scenario_config)
        
        # Lista per memorizzare le azioni aggregate per la timeline finale
        self.report = []

    def process_video(self, video_path, duration_window=2.0, skip_seconds=1.0):
        """
        Analizza il video estraendo sequenze di frame e coordinando Vision e Brain.
        """
        if not os.path.exists(video_path):
            print(f"[Error] Video non trovato: {video_path}")
            return

        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        max_duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
        
        current_sec = 0.0
        
        print(f"\n[Processor] Avvio analisi su: {os.path.basename(video_path)}")
        
        while cap.isOpened() and current_sec < max_duration:
            end_window = current_sec + duration_window
            print(f"\n--- WINDOW: {current_sec:.1f}s - {end_window:.1f}s ---")
            
            # 1. Estrazione di 4 frame significativi per la finestra temporale
            step = duration_window / 4.0
            timestamps = [
                current_sec,
                current_sec + step,
                current_sec + (step * 2),
                current_sec + duration_window
            ]
            frame_paths = self._extract_frames(cap, timestamps)
            
            if len(frame_paths) < 4:
                # cancella frame passati
                for p in frame_paths:
                    try: os.remove(p)
                    except: pass
                break

            # 2. (Gemini analizza i frame)
            print(" > Vision Analysis...", end=" ")
            manipulable_list = self.brain.get_nodes_by_category("manipulable_object")
            surface_list = self.brain.get_nodes_by_category("surface")
            
            raw_vision_prompt = self.config.get("vision_prompt_template")
            vision_prompt = raw_vision_prompt.format(
                manipulable_objects=manipulable_list,
                surfaces=surface_list
            )
            
            vision_data = self.vision.analyze_sequence(frame_paths, prompt_override=vision_prompt)
            
            if vision_data:
                print("OK.")
                # Riceve solo 2 valori: azione e oggetto
                action, obj = self.brain.decide_action(vision_data)
                
                print(f" > DECISION: [{action}] on [{obj}]")
                self._update_report(action, obj, current_sec, end_window)
            else:
                print("FAIL (Vision).")

            # Pulizia frame temporanei ciclo normale
            for p in frame_paths:
                try: os.remove(p)
                except: pass
            
            # Avanzamento temporale per la prossima finestra
            current_sec += skip_seconds

        cap.release()
        self._print_final_timeline()

    def _extract_frames(self, cap, timestamps):
        """
        Estrae i frame dal video ai timestamp specificati.
        """
        paths = []
        for i, ts in enumerate(timestamps):
            cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000)
            ret, frame = cap.read()
            if ret:
                fname = f"temp_f{i}_{time.time()}.jpg"
                path = os.path.join(self.output_dir, fname)
                cv2.imwrite(path, frame)
                paths.append(path)
        return paths

    def _update_report(self, action, obj, start, end):
        """Aggiorna la timeline garantendo continuità temporale."""
        if not self.report:
            self.report.append({"action": action, "object": obj, "start": start, "end": end})
            return

        last_entry = self.report[-1]

        # Aggrega se è la stessa azione
        if last_entry['action'] == action:
            last_entry['end'] = end
            if last_entry['object'] in ["NONE", "unknown"] and obj not in ["NONE", "unknown"]:
                last_entry['object'] = obj
        else:
            new_start = last_entry['end']
            self.report.append({"action": action, "object": obj, "start": new_start, "end": end})

    def _print_final_timeline(self):
        print("\n" + "="*65)
        print("                FINAL ROBOTIC ACTION TIMELINE")
        print("="*65)
        
        for i, entry in enumerate(self.report):
            action = entry['action']
            obj = entry['object']
            start = entry['start']
            end = entry['end']
            
            # Logica deterministica per visualizzazione
            dest_str = " " if action == "DROP" else ""
            obj_str = f"({obj})" if obj != "NONE" else ""
            
            print(f"{i+1:02d}. [{start:4.1f}s - {end:4.1f}s] : {action:<10} {obj_str:<15} {dest_str}")
            
        print("="*65 + "\n")