import { useToast } from "../components/Toast";

export function useCopyToast() {
  const notify = useToast();

  return async (text: string, label: string) => {
    if (!text) {
      notify("متنی برای کپی وجود ندارد.", "info");
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      notify(`${label} کپی شد.`);
    } catch {
      const field = document.createElement("textarea");
      field.value = text;
      field.style.position = "fixed";
      field.style.opacity = "0";
      const previousFocus = document.activeElement;
      const container = previousFocus?.closest("dialog[open]") ?? document.body;
      container.append(field);
      try {
        field.select();
        if (!document.execCommand("copy")) throw new Error("Clipboard copy unavailable");
        notify(`${label} کپی شد.`);
      } catch {
        notify("کپی انجام نشد. مجوز کلیپ‌بورد مرورگر را بررسی کنید.", "error");
      } finally {
        field.remove();
        if (previousFocus instanceof HTMLElement) previousFocus.focus({ preventScroll: true });
      }
    }
  };
}
