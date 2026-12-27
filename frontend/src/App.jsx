import { useState } from "react";
import ChatInput from "./components/ChatInput";
import ChatWindow from "./components/ChatWindow";
import ErrorMessage from "./components/ErrorMessage";
import EvalDashboard from "./components/EvalDashboard";
import Header from "./components/Header";
import { sendChatMessage, streamChatMessage } from "./services/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("chat");
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSend(question) {
    setError("");
    const userMsgId = `u-${Date.now()}`;
    const assistantMsgId = `a-${Date.now()}`;

    setMessages((prev) => [
      ...prev,
      { id: userMsgId, role: "user", content: question, finished: true },
    ]);
    setIsLoading(true);

    let streamedText = "";

    try {
      setMessages((prev) => [
        ...prev,
        {
          id: assistantMsgId,
          role: "assistant",
          content: "",
          sources: [],
          grounded: false,
          finished: false,
        },
      ]);

      await streamChatMessage({
        question,
        conversationId,
        onToken: (token) => {
          streamedText += token;
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId ? { ...m, content: streamedText } : m
            )
          );
        },
        onDone: (meta) => {
          if (meta.conversation_id) setConversationId(meta.conversation_id);
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? {
                    ...m,
                    content: streamedText || m.content,
                    sources: meta.sources || [],
                    grounded: Boolean(meta.grounded),
                    confidence: meta.confidence,
                    latencyMs: meta.latency_ms,
                    cached: Boolean(meta.cached),
                    finished: true,
                  }
                : m
            )
          );
        },
        onError: (msg) => {
          throw new Error(msg);
        },
      });
    } catch {
      
      try {
        const res = await sendChatMessage({
          question,
          conversationId,
          requestId: assistantMsgId,
        });
        if (res.conversation_id) setConversationId(res.conversation_id);
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: res.answer,
                  sources: res.sources || [],
                  grounded: Boolean(res.grounded),
                  confidence: res.confidence,
                  latencyMs: res.latency_ms,
                  cached: Boolean(res.cached),
                  finished: true,
                }
              : m
          )
        );
      } catch (fallbackErr) {
        setError(fallbackErr.message || "Failed to contact FinBase assistant.");
        setMessages((prev) => prev.filter((m) => m.id !== assistantMsgId));
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <Header activeTab={activeTab} onTabChange={setActiveTab} />

      {activeTab === "chat" ? (
        <main className="chat-card">
          <ChatWindow
            messages={messages}
            isLoading={isLoading}
            onSelectSuggestion={handleSend}
          />
          <ErrorMessage message={error} onDismiss={() => setError("")} />
          <ChatInput onSend={handleSend} disabled={isLoading} />
        </main>
      ) : (
        <EvalDashboard />
      )}
    </div>
  );
}