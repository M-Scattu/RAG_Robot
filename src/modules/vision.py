import google.generativeai as genai
import PIL.Image
import os
import json
import ast

class VisionSystem:
    def __init__(self, api_key):
        """
        Inizializza il sistema di visione con il modello Flash.
        """
        if not api_key:
            raise ValueError("API Key mancante per VisionSystem")
        
        genai.configure(api_key=api_key)
        # Modello Gemini impostato a  2.5-flash 
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def analyze_sequence(self, image_paths, prompt_override=None):
        """
        Analizza una sequenza di frame.
        """
        images = []
        try:
            # Caricamento immagini
            for p in image_paths:
                if os.path.exists(p):
                    images.append(PIL.Image.open(p))
            
            if len(images) < 4:
                print("[Vision] Errore: Frame insufficienti per l'analisi.")
                return {}

            final_prompt = prompt_override if prompt_override else "Describe action in JSON."
            
            # Chiamata al modello
            response = self.model.generate_content([final_prompt] + images)
            text = response.text.strip()
            
            # --- FASE 1: PULIZIA ---
            # Rimuove blocchi di codice se presenti
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            # Correzione doppie graffe
            if text.startswith("{{") and text.endswith("}}"):
                text = text.replace("{{", "{").replace("}}", "}")
            
            # --- FASE 2: ESTRAZIONE E PARSING ---
            start = text.find("{")
            end = text.rfind("}") + 1
            
            if start != -1 and end != 0:
                json_candidate = text[start:end]
                
                # Tentativo 1: JSON Standard
                try:
                    return json.loads(json_candidate)
                except json.JSONDecodeError:
                            print(f"[Vision Error] Parsing fallito. Testo grezzo: {text[:100]}...")
                            return {}
            else:
                print(f"[Vision Error] Nessun oggetto JSON trovato nella risposta.")
                return {}

        except Exception as e:
            print(f"[Vision Critical Error] {e}")
            return {} # Ritorna un dict vuoto
        finally:
            # Chiusura corretta delle risorse immagine
            for img in images:
                try:
                    img.close()
                except:
                    pass