import { useEffect, useMemo, useState } from "react";
import { createChatSocket, createSession, sendMessageOverWs } from "../api";
import MessageBubble from "./MessageBubble";
import InputBar from "./InputBar";

export default function ChatWindow() {
  const apiHttpUrl = useMemo(
    () => import.meta.env.VITE_BACKEND_HTTP_URL || "http://localhost:8000",
    []
  );
  const apiWsUrl = useMemo(
    () => import.meta.env.VITE_BACKEND_WS_URL || "ws://localhost:8000/ws/chat/",
    []
  );

  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [wsStatus, setWsStatus] = useState("disconnected");

  const [ws, setWs] = useState(null);

  useEffect(() => {
    let cancelled = false;
    async function init() {
      const session = await createSession(apiHttpUrl);
      if (cancelled) return;
      setSessionId(session.id);
    }
    init().catch((e) => {
      console.error(e);
    });
    return () => {
      cancelled = true;
    };
  }, [apiHttpUrl]);

  useEffect(() => {
    const socket = createChatSocket(apiWsUrl, {
      onOpen: () => setWsStatus("connected"),
      onClose: () => setWsStatus("disconnected"),
      onError: () => setWsStatus("error"),
      onMessage: (payload) => {
        if (!payload?.message) return;
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: payload.message, is_complete: payload.is_complete },
        ]);
      },
    });

    setWs(socket);
    return () => {
      socket?.close?.();
      setWs(null);
    };
  }, [apiWsUrl]);

  const onSend = async (text) => {
    if (!ws || ws.readyState !== 1) return;
    if (!sessionId) return;

    setMessages((prev) => [...prev, { role: "user", content: text }]);
    sendMessageOverWs(ws, { session_id: sessionId, message: text });
  };

  return (
    <div style={{ border: "1px solid #eee", borderRadius: 12, padding: 12 }}>
      <div style={{ marginBottom: 8, color: "#666", fontSize: 12 }}>
        WebSocket: {wsStatus}
      </div>

      <div
        style={{
          height: 420,
          overflow: "auto",
          padding: 8,
          background: "#fafafa",
          borderRadius: 10,
          display: "flex",
          flexDirection: "column",
          gap: 10,
        }}
      >
        {messages.map((m, idx) => (
          <MessageBubble key={idx} role={m.role} content={m.content} />
        ))}
      </div>

      <div style={{ marginTop: 12 }}>
        <InputBar onSend={onSend} disabled={!sessionId} />
      </div>
    </div>
  );
}

