from typing import Any, Dict, List

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import LeadReport, Message, Session
from .serializers import LeadReportSerializer, SessionSerializer


class SessionView(APIView):
    """
    Crea una sesión de conversación (sin auth) y devuelve el `session_id`.
    """

    def post(self, request):
        session = Session.objects.create()
        return Response(SessionSerializer(session).data, status=status.HTTP_201_CREATED)


class ChatView(APIView):
    """
    Recibe un mensaje, lo persiste y delega la lógica de preguntas/resumen al grafo LangGraph.
    """

    def post(self, request):
        session_id = request.data.get("session_id")
        message_text = request.data.get("message")

        if not session_id or not message_text:
            return Response(
                {"detail": "Se requieren `session_id` y `message`."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            session = Session.objects.get(pk=session_id)
        except Session.DoesNotExist:
            return Response({"detail": "Session no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        lead_report, _ = LeadReport.objects.get_or_create(session=session)
        lead_data = lead_report.lead_data or {}

        Message.objects.create(session=session, role=Message.Role.USER, content=str(message_text))

        # Import local para que el proyecto arranque incluso si falta algún runtime opcional.
        from agent.graph import build_graph

        messages_qs = session.messages.order_by("created_at")
        messages: List[Dict[str, str]] = [
            {"role": m.role, "content": m.content} for m in messages_qs
        ]

        graph = build_graph()
        state_input: Dict[str, Any] = {
            "session_id": str(session.id),
            "messages": messages,
            "name": lead_data.get("name", ""),
            "city": lead_data.get("city", ""),
            "interest_stage": lead_data.get("interest_stage", ""),
            "has_vehicle": lead_data.get("has_vehicle", ""),
            "available_capital": lead_data.get("available_capital", ""),
            "personal_timing": lead_data.get("personal_timing", ""),
            "business_experience": lead_data.get("business_experience", ""),
            "main_questions": lead_data.get("main_questions", ""),
            "qualified_profile": lead_data.get("qualified_profile", None),
            "current_state": lead_data.get("current_state", "apertura"),
            "hard_stop": bool(lead_data.get("hard_stop", False)),
        }

        state_out: Dict[str, Any] = graph.invoke(state_input)

        # Tomamos el último mensaje del asistente generado por el grafo.
        assistant_text = ""
        for m in reversed(state_out.get("messages", [])):
            if m.get("role") == "assistant":
                assistant_text = (m.get("content") or "").strip()
                break
        if not assistant_text:
            assistant_text = "Listo. Continúo cuando estés preparado/a."

        Message.objects.create(session=session, role=Message.Role.ASSISTANT, content=assistant_text)

        current_state = state_out.get("current_state")
        is_complete = current_state in ("__end__", "agenda", "no_calificado")

        # Persistimos snapshot del estado del flujo para la siguiente vuelta.
        lead_report.lead_data = {
            **(lead_report.lead_data or {}),
            "name": state_out.get("name", ""),
            "city": state_out.get("city", ""),
            "interest_stage": state_out.get("interest_stage", ""),
            "has_vehicle": state_out.get("has_vehicle", ""),
            "available_capital": state_out.get("available_capital", ""),
            "personal_timing": state_out.get("personal_timing", ""),
            "business_experience": state_out.get("business_experience", ""),
            "main_questions": state_out.get("main_questions", ""),
            "qualified_profile": state_out.get("qualified_profile", None),
            "current_state": state_out.get("current_state", "apertura"),
            "hard_stop": bool(state_out.get("hard_stop", False)),
        }

        if is_complete:
            lead_report.summary = assistant_text
        lead_report.save()

        if is_complete:
            return Response(
                {
                    "message": assistant_text,
                    "lead_report": LeadReportSerializer(lead_report).data,
                },
                status=status.HTTP_200_OK,
            )

        return Response({"message": assistant_text}, status=status.HTTP_200_OK)

