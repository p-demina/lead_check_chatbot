import json
from typing import Any, Dict, List

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async

from .models import Message, Session, LeadReport


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()

    async def disconnect(self, close_code):
        return

    async def receive(self, text_data=None, bytes_data=None):
        try:
            payload = json.loads(text_data or "{}")
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({"error": "Invalid JSON"}))
            return

        session_id = payload.get("session_id")
        message_text = payload.get("message")

        if not session_id or not message_text:
            await self.send(
                text_data=json.dumps({"error": "Se requieren `session_id` y `message`."})
            )
            return

        # Persiste el mensaje del usuario.
        try:
            session = await self._get_session(session_id)
        except Session.DoesNotExist:
            await self.send(text_data=json.dumps({"error": "Session no encontrada."}))
            return

        lead_report, lead_data = await self._get_or_init_report(session)

        await self._create_message(session=session, role=Message.Role.USER, content=str(message_text))

        messages = await self._get_messages(session=session)

        from agent.graph import build_graph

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

        assistant_text = ""
        for m in reversed(state_out.get("messages", [])):
            if m.get("role") == "assistant":
                assistant_text = (m.get("content") or "").strip()
                break
        if not assistant_text:
            assistant_text = "Listo. Continúo cuando estés preparado/a."

        await self._create_message(session=session, role=Message.Role.ASSISTANT, content=assistant_text)

        current_state = state_out.get("current_state")
        is_complete = current_state in ("__end__", "agenda", "no_calificado")

        await self._save_report_snapshot(
            session=session,
            state_out=state_out,
            assistant_text=assistant_text,
            is_complete=is_complete,
        )

        await self.send(
            text_data=json.dumps(
                {
                    "message": assistant_text,
                    "is_complete": bool(is_complete),
                }
            )
        )

    @database_sync_to_async
    def _get_session(self, session_id: str) -> Session:
        return Session.objects.get(pk=session_id)

    @database_sync_to_async
    def _create_message(self, session: Session, role: str, content: str) -> Message:
        return Message.objects.create(session=session, role=role, content=content)

    @database_sync_to_async
    def _get_messages(self, session: Session) -> List[Dict[str, str]]:
        return [
            {"role": m.role, "content": m.content}
            for m in session.messages.order_by("created_at")
        ]

    @database_sync_to_async
    def _get_or_init_report(self, session: Session) -> tuple[LeadReport, Dict[str, Any]]:
        report, _ = LeadReport.objects.get_or_create(session=session)
        return report, (report.lead_data or {})

    @database_sync_to_async
    def _save_report_snapshot(
        self,
        session: Session,
        state_out: Dict[str, Any],
        assistant_text: str,
        is_complete: bool,
    ) -> LeadReport:
        report, _ = LeadReport.objects.get_or_create(session=session)

        report.lead_data = {
            **(report.lead_data or {}),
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
            report.summary = assistant_text

        report.save()
        return report

