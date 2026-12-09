interface ToggleSwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: string;
  disabled?: boolean;
  className?: string;
  labelClassName?: string;
  dir?: "ltr" | "rtl";
}

/**
 * Shared on/off switch.
 *
 * Geometry is fixed so every switch lines up the same way:
 * track 44x24 with a 2px inset and a 20x20 thumb, so the thumb keeps an
 * identical 2px gap on all four sides in both states (travel = 20px).
 */
export default function ToggleSwitch({
  checked,
  onChange,
  label,
  disabled = false,
  className = "",
  labelClassName = "",
  dir,
}: ToggleSwitchProps) {
  const resolvedDirection = dir ?? "rtl";
  const thumbOffset = checked === (resolvedDirection === "ltr") ? 20 : 0;

  return (
    <div className={`inline-flex items-center gap-2 ${className}`} dir={resolvedDirection}>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className="switch-track shrink-0 cursor-pointer appearance-none border-0 p-0 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 disabled:cursor-not-allowed disabled:opacity-50"
        style={{
          position: "relative",
          display: "inline-block",
          width: "44px",
          height: "24px",
          boxSizing: "border-box",
          flex: "0 0 44px",
          overflow: "hidden",
          verticalAlign: "middle",
          lineHeight: 0,
          backgroundColor: checked ? "var(--color-primary)" : "var(--color-neutral)",
          transition: "background-color 260ms cubic-bezier(0.34, 1.56, 0.64, 1)",
        }}
      >
        <span
          aria-hidden="true"
          className="switch-thumb pointer-events-none block bg-white"
          style={{
            position: "absolute",
            display: "block",
            left: "2px",
            top: "2px",
            width: "20px",
            height: "20px",
            boxSizing: "border-box",
            transform: `translateX(${thumbOffset}px)`,
            transition: "transform 320ms cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 200ms ease",
            boxShadow: "0 1px 2px rgba(0,0,0,0.25)",
          }}
        />
      </button>
      <span className={labelClassName}>{label}</span>
    </div>
  );
}
