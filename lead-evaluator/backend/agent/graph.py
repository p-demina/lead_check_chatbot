from langgraph.graph import StateGraph, END
from .state import CarSharingLeadState
from .nodes import make_question, evaluate_answer, decide_next, summarize_lead, should_end


def build_graph():
    graph = StateGraph(CarSharingLeadState)

    graph.add_node("make_question", make_question)
    graph.add_node("evaluate_answer", evaluate_answer)
    graph.add_node("decide_next", decide_next)
    graph.add_node("summarize", summarize_lead)

    # Por cada `invoke(...)` procesamos la ultima respuesta del usuario
    # y generamos SOLO el siguiente mensaje del asistente (pregunta o cierre).
    graph.set_entry_point("evaluate_answer")
    graph.add_edge("evaluate_answer", "decide_next")

    graph.add_conditional_edges(
        "decide_next",
        should_end,
        {
            "make_question": "make_question",
            "summarize": "summarize",
        },
    )

    graph.add_edge("make_question", END)
    graph.add_edge("summarize", END)

    return graph.compile()


carsharing_graph = build_graph()
