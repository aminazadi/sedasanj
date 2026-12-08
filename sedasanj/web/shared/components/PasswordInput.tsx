import { useId, useState, type ComponentPropsWithoutRef } from "react";

type PasswordInputProps = Omit<ComponentPropsWithoutRef<"input">, "type"> & {
  containerClassName?: string;
};

export function PasswordInput({
  id,
  className,
  containerClassName,
  disabled,
  dir = "ltr",
  ...props
}: PasswordInputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const [visible, setVisible] = useState(false);
  const action = visible ? "پنهان‌سازی رمز" : "نمایش رمز";

  return (
    <span className={`relative block min-w-0 ${containerClassName ?? ""}`} dir={dir}>
      <input
        {...props}
        id={inputId}
        className={`w-full !pe-11 ${className ?? ""}`}
        type={visible ? "text" : "password"}
        disabled={disabled}
        dir={dir}
        spellCheck={false}
        autoCapitalize="none"
      />
      <button
        type="button"
        className="absolute inset-y-0 end-0 grid w-11 place-items-center rounded-none text-current hover:opacity-70 focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 disabled:opacity-50"
        aria-label={action}
        aria-controls={inputId}
        title={action}
        disabled={disabled}
        onClick={() => setVisible((previous) => !previous)}
      >
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
          <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z" />
          <circle cx="12" cy="12" r="2.5" />
          {visible && <path d="m3 3 18 18" />}
        </svg>
      </button>
    </span>
  );
}

export function CredentialInput({ type, ...props }: PasswordInputProps & { type: "password" | "text" }) {
  return type === "password" ? <PasswordInput {...props} /> : <input {...props} type={type} />;
}
