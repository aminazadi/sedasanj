export function SelectChevron({ className = "" }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      className={`shrink-0 ${className}`}
      viewBox="0 0 20 20"
      fill="none"
      stroke="var(--color-neutral)"
      strokeWidth={1.6}
      strokeLinecap="square"
    >
      <path d="m5 7.5 5 5 5-5" />
    </svg>
  );
}
