export default function SourceReferences({ sources }) {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="sources-wrap" aria-label="Source references">
      {sources.map((src, idx) => (
        <span key={`${src.document}-${src.section}-${idx}`} className="source-chip">
          {src.document} — {src.section}
          {src.page ? ` (p. ${src.page})` : ""}
        </span>
      ))}
    </div>
  );
}