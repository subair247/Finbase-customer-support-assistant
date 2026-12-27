import { useState } from "react";

const MAX_CHARS = 1000;

export default function ChatInput({ onSend, disabled }) {
  const [text, setText] = useState("");

  function submit() {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText("");
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <div className="input-bar">
      <div className="input-wrap">
        <textarea
          className="chat-input"
          placeholder="Ask about Fixed Deposits, UPI, Credit Cards, Savings, Loans, or KYC..."
          value={text}
          maxLength={MAX_CHARS}
          rows={1}
          disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <span className="char-count">
          {text.length}/{MAX_CHARS}
        </span>
      </div>

      <button
        type="button"
        className="send-btn"
        disabled={disabled || !text.trim()}
        onClick={submit}
      >
        Send
      </button>
    </div>
  );
}