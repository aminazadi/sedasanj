import { Link } from "react-router-dom";

export default function CallProcessingError({ status, code, detail }: {
  status: string;
  code: string | null;
  detail: string | null;
}) {
  const retryable = status === "failed_retryable";
  return (
    <section className="border border-[var(--badge-danger-border)] bg-canvas" aria-labelledby="call-processing-error-title">
      <div className="flex items-start gap-3 border-s-4 border-[var(--color-danger)] p-4 sm:p-5">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center border border-[var(--badge-danger-border)] text-[var(--color-danger)]" aria-hidden="true">
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square"><path d="M12 3 2.5 20h19L12 3ZM12 9v5M12 17h.01" /></svg>
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="call-processing-error-title" className="text-sm font-bold text-ink">{retryable ? "پردازش با خطای موقت روبه‌رو شد" : "پردازش تماس متوقف شد"}</h2>
            <span className="border border-[var(--badge-danger-border)] px-2 py-1 text-[11px] text-[var(--color-danger)]">{retryable ? "تلاش مجدد" : "نیازمند بررسی"}</span>
          </div>
          <p className="mt-2 text-xs leading-6 text-[var(--color-neutral)]">
            {retryable ? "گزارش پردازش را بررسی کنید؛ در صورت تداوم خطا با پشتیبانی تماس بگیرید." : "جزئیات خطا را بررسی کنید و پس از رفع علت، پردازش یا تحلیل مجدد را از بالای صفحه انجام دهید."}
          </p>
          {code === "asr_no_speech" ? <Link className="mt-2 inline-block text-xs text-[var(--color-primary)] underline underline-offset-4" to="/help/errors/asr_no_speech">راهنمای تشخیص گفتار</Link> : null}
          <details className="group mt-4 border-t border-[color:var(--line)] pt-3">
            <summary className="flex w-fit cursor-pointer list-none items-center gap-2 text-xs font-medium text-[var(--color-primary)] [&::-webkit-details-marker]:hidden">
              <svg viewBox="0 0 24 24" className="h-4 w-4 transition-transform group-open:rotate-180" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
              جزئیات فنی خطا
            </summary>
            <div className="mt-3 space-y-3 border border-[color:var(--line)] bg-[var(--color-selected)] p-3">
              {code ? <div className="flex flex-wrap items-center gap-2 text-xs"><span className="text-[var(--color-neutral)]">کد خطا</span><code dir="ltr" className="break-all text-ink">{code}</code></div> : null}
              {detail ? <div><p className="mb-1 text-xs text-[var(--color-neutral)]">پیام فنی</p><p className="whitespace-pre-wrap break-words text-xs leading-6 text-ink" dir="auto">{detail}</p></div> : null}
            </div>
          </details>
        </div>
      </div>
    </section>
  );
}
