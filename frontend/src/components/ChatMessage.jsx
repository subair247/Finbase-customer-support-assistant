import SourceReferences from "./SourceReferences";

export default function ChatMessage({ message }) {
  const isAssistant = message.role === "assistant";

  return (
    <div className={`msg-row ${message.role}`}>
      <div className="msg-bubble">{message.content}</div>

      {isAssistant && message.finished && (
        <>
          <SourceReferences sources={message.sources} />
          <div className="msg-meta">
            <span className={`badge ${message.grounded ? "grounded" : "ungrounded"}`}>
              {message.grounded ? "Grounded" : "Not in policy"}
            </span>
            {typeof message.confidence === "number" && (
              <span>Confidence: {Math.round(message.confidence * 100)}%</span>
            )}
            {typeof message.latencyMs === "number" && (
              <span>{Math.round(message.latencyMs)} ms</span>
            )}
            {message.cached && <span>Cached</span>}
          </div>
        </>
      )}
    </div>
  );
}