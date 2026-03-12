import networkx as nx
import pickle
import os
import google.generativeai as genai

class Brain:
    def __init__(self, api_key, scenario_config):
        """
        Inizializza il cervello con la configurazione dello scenario e il KG.
        """
        self.config = scenario_config
        self.kg = self._load_kg(self.config["kg_path"])
        self.is_held = False # Stato iniziale: pinza vuota
        # Configurazione Gemini con il modello specifico richiesto
        genai.configure(api_key=api_key)
        self.reasoner = genai.GenerativeModel('gemini-2.5-flash')

    def _load_kg(self, path):
        """Carica il grafo NetworkX dal file .pkl"""
        if os.path.exists(path):
            try:
                with open(path, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                print(f"[Brain] Errore caricamento file PKL: {e}")
        return nx.DiGraph()
   
   #NON USATO PERCHE POTREBBE DANNEGGIARE I SUCCESSIVI LOG (RICHEDE VIDEO MIGLORE)
    def _get_filtered_actions(self):
        """Ritorna solo le azioni logicamente possibili basate sullo stato."""
        all_actions = self.config["valid_actions"]
        if not self.is_held:
            # Rimuove azioni che richiedono di avere già l'oggetto
            return [a for a in all_actions if a not in ["DROP", "LIFT", "ROTATE"]]
        else:
            # Rimuove l'azione di presa se l'oggetto è già impugnato
            return [a for a in all_actions if a != "GRASP"]
       
    def get_context(self, obj_name):
        """Recupera le relazioni dell'oggetto dal KG per fornirle all'LLM."""
        if not obj_name or obj_name == "NONE" or not self.kg.has_node(obj_name):
            return "Nessun contesto diretto dal Knowledge Graph."
       
        context_parts = []
        for _, neighbor, data in self.kg.out_edges(obj_name, data=True):
            relation = data.get('label', 'related_to')
            context_parts.append(f"{obj_name} --{relation}--> {neighbor}")
        return "; ".join(context_parts)

    def _get_dynamic_actions(self):
        """Estrae dinamicamente i nodi 'action' dal Knowledge Graph (NetworkX)."""
        try:
            # 1. Estrae i nodi filtrando per category == "action"
            # 2. Converte i nomi in MAIUSCOLO per coerenza con il parsing
            action_nodes = [
                str(node).upper() for node, attr in self.kg.nodes(data=True)
                if attr.get("category") == "action"
            ]
           
            # Controllo di sicurezza: se la lista è vuota
            if not action_nodes:
                print("[Brain Warning] Zero nodi trovati. L'attributo 'category' == 'action' è corretto?")
                return '["GRASP", "LIFT", "ROTATE", "MOVE", "DROP", "IDLE"]'
               
            # Aggiunge "IDLE" come azione di default se il KG non la prevede
            if "IDLE" not in action_nodes:
                action_nodes.append("IDLE")
               
            return str(action_nodes)
           
        except AttributeError:
            print("[Brain Warning] self.kg non sembra essere un oggetto NetworkX valido. Uso fallback.")
            return '["GRASP", "LIFT", "ROTATE", "MOVE", "DROP", "IDLE"]'
        except Exception as e:
            print(f"[Brain Warning] Errore imprevisto nell'estrazione dal KG: {e}. Uso fallback.")
            return '["GRASP", "LIFT", "ROTATE", "MOVE", "DROP", "IDLE"]'

    def get_nodes_by_category(self, category):
        """
        Estrae dinamicamente dal KG i nodi appartenenti a una specifica categoria.
        (es. 'manipulable_object' o 'surface')
        Restituisce una stringa formattata come lista (es: "['Blue_Cylinder']").
        """
        # Controllo di sicurezza: se il grafo non è caricato
        if getattr(self, 'kg', None) is None:
            return "[]"
            
        try:
            
            nodes = [
                str(node) for node, attr in self.kg.nodes(data=True) 
                if attr.get("category") == category
            ]
            
            # Restituisce la lista come stringa, oppure "[]" se vuota
            return str(nodes) if nodes else "[]"
            
        except Exception as e:
            print(f"[Brain Warning] Errore nell'estrazione della categoria {category}: {e}")
            return "[]"
        
    def decide_action(self, vision_data):
        """
        Analizza la visione, interroga il KG per le azioni valide e decide l'output.
        """
        # 1. Recupero dal KG
        allowed_actions = self._get_dynamic_actions()
       
       
        if not isinstance(vision_data, dict):
            print(f"[Brain Warning] Vision data non è un dizionario.")
            vision_data = {}

        description = vision_data.get("action_description", "No description")
        obj_name_vision = vision_data.get("visible_held_object", "NONE")
       
        kg_context = self.get_context(obj_name_vision)
       
        # 2. Inserimento dinamico delle azioni valide nel prompt
        prompt = self.config["decision_prompt_template"].format(
            description=description,
            object_name=obj_name_vision,
            kg_context=kg_context,
            valid_actions=allowed_actions
        )
       
        try:
            # Generazione Neuro-Simbolica
            response = self.reasoner.generate_content(prompt)
            raw_line = response.text.split('\n')[0].strip().upper().replace('*', '')
           
            action = "IDLE"
            target_obj = obj_name_vision

            # Parsing  del formato ACTION | OBJECT
            if "|" in raw_line:
                parts = [p.strip() for p in raw_line.split("|")]
                action = parts[0].upper()
                if len(parts) > 1:
                    target_obj = parts[1].upper() if obj_name_vision == "NONE" else obj_name_vision.upper()
            else:
                action = raw_line.upper()
                target_obj = obj_name_vision.upper()

            # 3. AGGIORNAMENTO STATO (non usato in questo scenario)
            if action == "GRASP":
                self.is_held = True
            elif action == "DROP":
                self.is_held = False

            return action, target_obj
           
        except Exception as e:
            print(f"[Brain Error] Fallimento nel ragionamento: {e}")
            return "IDLE", "NONE"