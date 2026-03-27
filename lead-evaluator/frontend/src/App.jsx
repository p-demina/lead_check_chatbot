import ChatWindow from "./components/ChatWindow";

export default function App() {
  return (
    <div style={{ maxWidth: 720, margin: "24px auto", padding: "0 16px" }}>
      <h1 style={{ marginBottom: 16 }}>Lead Evaluator</h1>
      <ChatWindow />
    </div>
  );
}

