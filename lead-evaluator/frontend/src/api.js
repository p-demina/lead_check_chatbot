export async function createSession(httpBaseUrl) {
  const res = await fetch(`${httpBaseUrl}/api/session/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Failed to create session: ${res.status} ${text}`);
  }
  return res.json();
}

export function createChatSocket(wsUrl, { onOpen, onClose, onError, onMessage }) {
  const socket = new WebSocket(wsUrl);

  socket.onopen = () => onOpen?.();
  socket.onclose = () => onClose?.();
  socket.onerror = () => onError?.();

  socket.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data);
      onMessage?.(payload);
    } catch {
      // Si el backend envía texto plano.
      onMessage?.({ message: String(event.data) });
    }
  };

  return socket;
}

export function sendMessageOverWs(socket, payload) {
  if (!socket || socket.readyState !== 1) return;
  socket.send(JSON.stringify(payload));
}

