interface Props {
  periodReliability?: string;
  isOod?: boolean;
  isStale?: boolean;
  reason?: string;
}

export function ReliabilityBanner({ periodReliability, isOod, isStale, reason }: Props) {
  const show = periodReliability === "unreliable" || isOod || isStale;
  if (!show) return null;

  const messages: string[] = [];
  if (periodReliability === "unreliable") {
    messages.push("Period flagged as unreliable due to distribution or score drift.");
  }
  if (isOod) {
    messages.push("Input is out of distribution relative to the training set; abstaining.");
  }
  if (isStale) {
    messages.push("Model is outside its validated horizon (stale); no live score shown.");
  }
  if (reason) messages.push(reason);

  return (
    <div className="banner banner-warn" role="status" aria-live="polite" style={{ marginBottom: 12 }}>
      <strong>Reliability Warning:</strong> {messages.join(" ")}
    </div>
  );
}
