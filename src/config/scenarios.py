import os

#
try:
    from .settings import KG_DIR
except ImportError:

    try:
        from config.settings import KG_DIR
    except ImportError:
    
        from src.config.settings import KG_DIR
    
SCENARIOS = {
    "humanoid_test": {
        # --- METADATI ---
        "name": "Humanoid Robot - Cylinder Manipulation",
        "kg_path": KG_DIR / "humanoid_kg.pkl",

        # --- PROMPT DI VISIONE ---
        "vision_prompt_template": """
Analyze the provided sequence of 4 frames showing a robotic arm manipulation.

CONTEXT:
- {manipulable_objects} : The object to manipulate.
- {surfaces} : The surface.
- "Gripper": The robot hand/end-effector.

OUTPUT JSON FORMAT (Strictly follow this schema):
{{
    "gripper_status": "open", // Options: ["open", "closed"]
    "visible_held_object": "NONE", // Options: {manipulable_objects} + ["NONE"]
    "surface": "NONE", // Options: {surfaces} + ["NONE"]
    "action_description": "A concise description of the motion observed across the 4 frames."
}}
""",

        "decision_prompt_template": """
You are the Robot Control Unit. Your task is to map vision data and Knowledge Graph (KG) rules into a single command.

INPUT DATA:
- Vision Description: {description}
- Detected Object: {object_name}
- KG Constraints: {kg_context}

OPERATIONAL RULES:
1. Valid Actions: {valid_actions}
2. Logic: If no action is clear, default to IDLE.

MANDATORY OUTPUT FORMAT:
[SELECTED ACTION] | [OBJECT]
(Example: GRASP | Blue_Cylinder)

Response:
"""
    }
}