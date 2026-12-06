export function syncEditorTheme(doc: Document) {
  const source = document.documentElement;
  const apply = () => {
    const mode = source.getAttribute("data-theme");
    if (mode) doc.documentElement.setAttribute("data-theme", mode);
    else doc.documentElement.removeAttribute("data-theme");
  };
  apply();
  const observer = new MutationObserver(apply);
  observer.observe(source, { attributes: true, attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}
