const SAMPLE_QUESTIONS = [
  "What is the minimum deposit for a FinBase Fixed Deposit?",
  "How long does a failed UPI transaction auto-reversal take?",
  "What is the foreclosure charge on a personal loan before 24 months?",
  "What documents do I need for Video KYC?",
  "Can I get a 30-year home loan from FinBase?",
];

export default function SuggestedQuestions({ onSelect }) {
  return (
    <div className="suggested-grid">
      {SAMPLE_QUESTIONS.map((q) => (
        <button
          key={q}
          type="button"
          className="suggested-btn"
          onClick={() => onSelect(q)}
        >
          {q}
        </button>
      ))}
    </div>
  );
}