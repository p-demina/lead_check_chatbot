import { useState } from "react";

export default function InputBar({ onSend, disabled }) {
  const [text, setText] = useState("");

  const send = () => {
    const trimmed = text.trim();
    if (!trimmed) return;
    onSend(trimmed);
    setText("");
  };

  return (
    <div style={{ display: "flex", gap: 8 }}>
      <input
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") send();
        }}
        placeholder="Escribe tu mensaje..."
        style={{
          flex: 1,
          padding: "10px 12px",
          border: "1px solid #ddd",
          borderRadius: 10,
          outline: "none",
        }}
        disabled={disabled}
      />
      <button
        onClick={send}
        disabled={disabled}
        style={{
          padding: "10px 14px",
          borderRadius: 10,
          border: "1px solid #ddd",
          background: disabled ? "#f3f4f6" : "#111827",
          color: disabled ? "#6b7280" : "white",
          cursor: disabled ? "not-allowed" : "pointer",
        }}
      >
        Enviar
      </button>
    </div>
  );
}

