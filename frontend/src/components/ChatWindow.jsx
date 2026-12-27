import { useEffect, useRef } from "react";
import ChatMessage from "./ChatMessage";
import LoadingIndicator from "./LoadingIndicator";
import SuggestedQuestions from "./SuggestedQuestions";

export default function ChatWindow({ messages, isLoading, onSelectSuggestion }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  return (
    <div className="chat-window">
      {messages.length === 0 ? (
        <div className="welcome-box">
          <h2>How can I help with FinBase today?</h2>
          <p>
            Every answer is grounded in FinBase policy documents with exact section
            citations.
          </p>
          <SuggestedQuestions onSelect={onSelectSuggestion} />
        </div>
      ) : (
        messages.map((msg) => <ChatMessage key={msg.id} message={msg} />)
      )}

      {isLoading && <LoadingIndicator />}
      <div ref={bottomRef} />
    </div>
  );
}