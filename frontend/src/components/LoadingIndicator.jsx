export default function LoadingIndicator() {
  return (
    <div className="loading-row" role="status" aria-live="polite">
      <span className="dot" />
      <span className="dot" />
      <span className="dot" />
      <span>Searching FinBase policies...</span>
    </div>
  );
}