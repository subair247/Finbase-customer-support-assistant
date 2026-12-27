export default function Header({ activeTab, onTabChange }) {
  return (
    <header className="header">
      <div>
        <h1 className="header-title">FinBase Customer Support Assistant</h1>
        <p className="header-subtitle">
          Grounded RAG answers with section-level policy citations
        </p>
      </div>

      <nav className="tab-group" aria-label="View switcher">
        <button
          type="button"
          className={`tab-btn ${activeTab === "chat" ? "active" : ""}`}
          onClick={() => onTabChange("chat")}
        >
          Chat
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === "eval" ? "active" : ""}`}
          onClick={() => onTabChange("eval")}
        >
          Evaluation Dashboard
        </button>
      </nav>
    </header>
  );
}