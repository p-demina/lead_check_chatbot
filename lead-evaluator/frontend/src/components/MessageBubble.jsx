export default function MessageBubble({ role, content }) {
  const isUser = role === "user";
  return (
    <div style={{ display: "flex", justifyContent: isUser ? "flex-end" : "flex-start" }}>
      <div
        style={{
          maxWidth: 520,
          whiteSpace: "pre-wrap",
          padding: "10px 12px",
          borderRadius: 14,
          background: isUser ? "#2563eb" : "#e5e7eb",
          color: isUser ? "white" : "#111827",
          fontSize: 14,
          lineHeight: 1.35,
        }}
      >
        {content}
      </div>
    </div>
  );
}

