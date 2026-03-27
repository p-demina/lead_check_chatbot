"""
from typing import Dict, List, Literal, TypedDict


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class AgentState(TypedDict):
    session_id: str
    messages: List[ChatMessage]

    # Cargados en tiempo de ejecución a partir de questions.yaml
    questions: List[Dict[str, str]]

    # Respuestas agregadas (id_question -> answer)
    answers: Dict[str, str]
    step: int

    # Salida final
    assistant_text: str
    lead_data: Dict[str, str]
    summary: str
    is_complete: bool
"""

from typing import TypedDict, List, Optional

class CarSharingLeadState(TypedDict):
    session_id: str
    messages: List[dict]           # historial completo de la conversación

    # Datos del lead (espejo exacto de procesar_datos_usuario_CarSharing)
    name: str
    city: str
    interest_stage: str            # "explorando" | "valorando_activamente"
    has_vehicle: str               # "sí" | "no" | "pendiente"
    available_capital: str         # "cumple" | "no_cumple" | "pendiente"
    personal_timing: str           # "ahora" | "medio_plazo" | "sin_definir"
    business_experience: str       # "sí" | "no" | "algo"
    main_questions: str            # texto libre con dudas expresadas
    qualified_profile: Optional[bool]

    # Control de flujo interno
    current_state: str             # estado actual del flujo (ver lista abajo)
    hard_stop: bool                # True si no pasa el filtro de capital