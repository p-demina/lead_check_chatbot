import yaml
from pathlib import Path
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from .state import CarSharingLeadState
from .prompts import SYSTEM_PROMPT, MAKE_QUESTION_PROMPT, EVALUATE_ANSWER_PROMPT, DECIDE_NEXT_STATE_PROMPT

# Carga questions.yaml una sola vez al iniciar
QUESTIONS = yaml.safe_load(
    (Path(__file__).parent.parent / "questions.yaml").read_text()
)

# LLM de OpenAI (ChatGPT)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


def make_question(state: CarSharingLeadState) -> CarSharingLeadState:
    """Genera la siguiente pregunta según el estado actual."""
    current = state["current_state"]
    state_config = QUESTIONS["states"].get(current, {})

    prompt = MAKE_QUESTION_PROMPT.format(
        state_summary=_build_state_summary(state),
        current_state=current,
        state_goal=state_config.get("objetivo", ""),
        pending_vars=_get_pending_vars(state, state_config),
        recent_messages=state["messages"][-4:],
    )

    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ])

    state["messages"].append({"role": "assistant", "content": response.content})
    return state


def evaluate_answer(state: CarSharingLeadState) -> CarSharingLeadState:
    """Extrae datos confirmados de la última respuesta del usuario."""
    current = state["current_state"]
    state_config = QUESTIONS["states"].get(current, {})

    last_user_msg = next(
        (m["content"] for m in reversed(state["messages"]) if m["role"] == "user"),
        ""
    )

    prompt = EVALUATE_ANSWER_PROMPT.format(
        user_message=last_user_msg,
        current_state=current,
        pending_vars=_get_pending_vars(state, state_config),
    )

    response = llm.invoke([HumanMessage(content=prompt)])

    try:
        import json
        extracted = json.loads(response.content)
        for key, value in extracted.items():
            if key not in CarSharingLeadState.__annotations__:
                continue
            if value is None:
                continue
            if isinstance(value, str) and not value.strip():
                continue
            # Importante: permitir valores falsy como `False` y `0`.
            state[key] = value
        # Detectar hard stop en capital
        if current == "capital" and state.get("available_capital") == "no_cumple":
            state["hard_stop"] = True
            state["qualified_profile"] = False
    except Exception:
        pass  # Si no parsea, no actualiza — nunca inventa datos

    return state


def decide_next(state: CarSharingLeadState) -> CarSharingLeadState:
    """Determina el siguiente estado del flujo."""
    FLOW = {
        "apertura":          ["ubicacion"],
        "ubicacion":         ["contexto"],
        "contexto":          ["capital"],
        "capital":           ["momento_personal", "no_calificado"],
        "momento_personal":  ["dudas"],
        "dudas":             ["cierre"],
        "cierre":            ["agenda", "no_calificado"],
        "agenda":            ["__end__"],
        "no_calificado":     ["__end__"],
    }

    current = state["current_state"]

    # Hard stop: capital no cumple
    if state.get("hard_stop") and current == "capital":
        state["current_state"] = "no_calificado"
        return state

    # Cierre: evaluar si encaja
    if current == "cierre":
        if state.get("qualified_profile"):
            state["current_state"] = "agenda"
        else:
            state["current_state"] = "no_calificado"
        return state

    # Flujo normal: avanzar al siguiente
    next_states = FLOW.get(current, ["__end__"])
    state["current_state"] = next_states[0]
    return state


def summarize_lead(state: CarSharingLeadState) -> CarSharingLeadState:
    """Genera resumen final del lead para el equipo."""
    tool_payload = {
        "name": state.get("name", ""),
        "city": state.get("city", ""),
        "interest_stage": state.get("interest_stage", ""),
        "has_vehicle": state.get("has_vehicle", ""),
        "available_capital": state.get("available_capital", ""),
        "personal_timing": state.get("personal_timing", ""),
        "business_experience": state.get("business_experience", ""),
        "main_questions": state.get("main_questions", ""),
        "qualified_profile": state.get("qualified_profile", False),
    }
    # Aquí se llamaría a procesar_datos_usuario_CarSharing con el payload final
    state["messages"].append({
        "role": "system",
        "content": f"LEAD_DATA_FINAL: {tool_payload}"
    })

    qualified = state.get("qualified_profile")
    if qualified is True:
        assistant_text = (
            "Perfecto. Gracias por tu información. "
            "Si encaja, el equipo coordinará contigo una videollamada."
        )
    elif qualified is False:
        assistant_text = (
            "Gracias por tu información. En este momento no encaja el perfil, "
            "pero si cambia tu situación te recontactamos."
        )
    else:
        assistant_text = "Listo. Ya tengo tus respuestas. Te contactaremos cuando corresponda."

    state["messages"].append({"role": "assistant", "content": assistant_text})
    return state


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _build_state_summary(state: CarSharingLeadState) -> str:
    fields = ["name", "city", "interest_stage", "has_vehicle",
              "available_capital", "personal_timing", "business_experience"]
    return " | ".join(f"{f}={state.get(f, '?')}" for f in fields if state.get(f))


def _get_pending_vars(state, state_config) -> list:
    vars_needed = state_config.get("variables_a_guardar") or \
                  ([state_config.get("variable_a_guardar")] if state_config.get("variable_a_guardar") else [])
    return [v for v in vars_needed if not state.get(v)]


# ─── Condicional de fin ────────────────────────────────────────────────────

def should_end(state: CarSharingLeadState) -> str:
    if state["current_state"] in ("__end__", "agenda", "no_calificado"):
        return "summarize"
    return "make_question"