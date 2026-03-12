import networkx as nx
import pickle
import os
import sys
import matplotlib.pyplot as plt

# --- 1. GESTIONE IMPORT ROBUSTA (CORRETTA) ---
# Ottieni la cartella corrente (tools)
current_dir = os.path.dirname(os.path.abspath(__file__))

# Risali di un solo livello per trovare la Root del progetto
project_root = os.path.dirname(current_dir)

# Aggiungi la root al percorso di Python
if project_root not in sys.path:
    sys.path.append(project_root)

try:
    # IMPORT CORRETTO: Passiamo attraverso 'src'
    from src.config import settings
except ImportError as e:
    print(f"\n[ERRORE CRITICO] Non riesco a trovare 'src.config.settings'")
    print(f"Sto cercando a partire da: {project_root}")
    print("Verifica che esista: src/config/settings.py e src/config/__init__.py\n")
    raise e

# --- 2. SALVATAGGIO E VISUALIZZAZIONE ---

def save_graph_to_disk(G):
    output_path = settings.KG_FILE_PATH
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'wb') as f:
        pickle.dump(G, f)
    print(f"[KG] Grafo salvato in: {output_path}")

def visualize_and_save_graph(G):
    print("Generazione immagine del grafo...")
    base_folder = os.path.dirname(settings.KG_FILE_PATH)
    image_path = os.path.join(base_folder, "humanoid_kg_viz.png")

    plt.figure(figsize=(12, 8))
    pos = nx.spring_layout(G, seed=42, k=2.0)

    color_map = []
    for node in G:
        cat = G.nodes[node].get('category', 'unknown')
        if cat == "scene_object":    color_map.append('#90EE90') # Verde (Oggetti Reali)
        elif cat == "action":        color_map.append('#FF7F50') # Arancio (Azioni)
        elif "state" in cat:         color_map.append('#D3D3D3') # Grigio (Stati)
        else:                        color_map.append('#ADD8E6') # Blu

    nx.draw_networkx_nodes(G, pos, node_color=color_map, node_size=3000, edgecolors='black', alpha=0.9)
    nx.draw_networkx_edges(G, pos, edge_color='gray', arrows=True, arrowsize=20, width=1.5)
    nx.draw_networkx_labels(G, pos, font_size=9, font_weight="bold")
    
    edge_labels = nx.get_edge_attributes(G, 'label')
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='darkblue', font_size=8)

    plt.title("Scenario KG: Industrial Manipulator (Cylinder & Table)", fontsize=16)
    plt.axis('off')
    
    try:
        plt.savefig(image_path, bbox_inches='tight')
        print(f"[IMG] Grafico salvato in: {image_path}")
    except Exception as e:
        print(f"[IMG ERROR] {e}")
    finally:
        plt.close()

# --- 3. COSTRUZIONE DEL GRAFO (SCENARIO MANIPOLATORE) ---

def build_kg():
    G = nx.DiGraph()
    print("--- COSTRUZIONE KG (MANIPULATOR SCENARIO) ---")

    # A. AZIONI POSSIBILI
    actions = ["Grasp", "Drop", "Move", "Rotate", "Lift"]
    for act in actions: 
        G.add_node(act, category="action")
    
    states = ["Hand_Open", "Hand_Closed"]
    for st in states: 
        G.add_node(st, category="state")

    # B. OGGETTI REALI SCENARIO
    G.add_node("Blue_Cylinder", category="manipulable_object")
    G.add_node("White_Table", category="surface")

    # C. RELAZIONI DIRETTE
    relations = [
        # 1. CILINDRO
        ("Blue_Cylinder", "affords_action", "Grasp"),
        ("Blue_Cylinder", "affords_action", "Lift"),
        ("Blue_Cylinder", "affords_action", "Rotate"),
        
        # 2. RELAZIONI SPAZIALI
        ("Blue_Cylinder", "can_be_dropped", "White_Table"),
        ("White_Table", "affords_action", "Drop"),
        ("White_Table", "intended_surface_for", "Blue_Cylinder"),

        # 3. LOGICA DEGLI STATI
        ("Hand_Open", "allows", "Grasp"),
        ("Hand_Closed", "allows", "Rotate"),
        ("Hand_Closed", "allows", "Move"),
        ("Hand_Closed", "allows", "Drop")
    ]

    for source, rel, target in relations:
        G.add_edge(source, target, label=rel)

    return G

if __name__ == "__main__":
    grafo = build_kg()
    save_graph_to_disk(grafo)
    visualize_and_save_graph(grafo)