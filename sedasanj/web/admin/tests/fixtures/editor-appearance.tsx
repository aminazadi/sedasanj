import { ToastProvider } from "../../src/components/Toast";
import React from "react";
import tinymce from "tinymce";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import RichTextEditor from "../../src/components/RichTextEditor";
import RichDocumentEditor from "../../../client/src/components/RichDocumentEditor";
import MarkdownMessage from "../../../client/src/components/MarkdownMessage";
import { ReleaseNotes } from "../../../shared/components/ReleaseTimeline";
import "../../src/index.css";
import "../../../client/src/components/markdown-content.css";
import "../../../client/src/components/document-print.css";
import "../../../client/src/pages/Landing.css";
import "../../../client/src/pages/PublicPages.css";

const html = `<h2>عنوان آزمایشی</h2><h3>زیرعنوان</h3><h4>عنوان بخش</h4>
<p>متن <strong>برجسته</strong> و <em>تأکید</em> و <u>زیرخط</u> و <s>حذف</s>
و <code>inline_code</code> و <mark>علامت</mark> و <a href="https://example.com">پیوند</a></p>
<ul><li>فهرست</li></ul><ol><li>ترتیب</li></ol><blockquote>نقل قول</blockquote>
<pre class="language-bash"><code>echo "ready"</code></pre>
<table><thead><tr><th>عنوان</th></tr></thead><tbody><tr><td>محتوا</td></tr></tbody></table><hr>`;
const markdown = `# سند آزمایشی

## عنوان آزمایشی

### زیرعنوان

متن **برجسته** و *تأکید* و [پیوند](https://example.com)

- فهرست

1. ترتیب

> نقل قول

\`\`\`js
const ready = true;
\`\`\`

| عنوان |
| --- |
| محتوا |

---`;

function App() {
  return (
    <MemoryRouter>
      <main style={{ padding: 24, background: "#f2f0ef" }}>
        <section id="release">
          <RichTextEditor value={html} onChange={() => {}} />
          <ReleaseNotes html={html} sanitize={(value) => value} />
        </section>
        <section id="help">
          <RichTextEditor value={html} onChange={() => {}} onPickMedia={() => {}} />
          <div className="public-site marketing-site">
            <div className="prose-help" dangerouslySetInnerHTML={{ __html: html }} />
          </div>
        </section>
        <section id="document">
          <RichDocumentEditor content={markdown} expectedContent={markdown} path="/unused"
            onSaved={() => {}} onDraftChange={() => {}} />
          <div className="document-body"><MarkdownMessage content={markdown} /></div>
        </section>
        <pre id="results">waiting</pre>
      </main>
    </MemoryRouter>
  );
}
document.documentElement.dataset.theme = "light";
createRoot(document.getElementById("root")!).render(<ToastProvider><App /></ToastProvider>);

function themeColor(token: string) {
  const sample = document.createElement("span");
  sample.style.color = `var(${token})`;
  document.body.append(sample);
  const color = getComputedStyle(sample).color;
  sample.remove();
  return color;
}

const timer = setInterval(async () => {
  const frames = Array.from(document.querySelectorAll<HTMLIFrameElement>("iframe.tox-edit-area__iframe"));
  if (frames.length !== 3 || frames.some((frame) => !frame.contentDocument?.querySelector("h2"))) return;
  clearInterval(timer);
  await document.fonts.ready;
  await Promise.all(frames.map((frame) => frame.contentDocument!.fonts.ready));
  const properties = [
    "font-family", "font-size", "font-weight", "font-synthesis", "line-height", "color",
    "background-color", "margin-top", "margin-bottom", "padding-top", "padding-right",
    "padding-bottom", "padding-left", "border-top-width", "border-top-color", "text-align",
    "direction", "list-style-type",
  ];
  const failures: string[] = [];
  for (const frame of frames) {
    if (!frame.contentDocument!.fonts.check("14px YekanBakh")) failures.push("Local body font unavailable");
  }
  if (!frames[1].contentDocument!.fonts.check('22px YekanBakh')) {
    failures.push("Local heading font unavailable");
  }
  const helpHeading = frames[1].contentDocument!.querySelector("h2")!;
  const headingStyle = frames[1].contentWindow!.getComputedStyle(helpHeading);
  if (!headingStyle.fontFamily.startsWith("YekanBakh") || headingStyle.fontSize !== "22px") {
    failures.push("Help heading must use normalized YekanBakh typography");
  }
  const cases = [
    [0, "release", ".release-notes"],
    [1, "help", ".prose-help"],
    [2, "document", ".document-body .markdown-message"],
  ] as const;
  function checkToolbars() {
    const canvas = themeColor("--color-canvas");
    const primary = themeColor("--color-primary");
    const selected = themeColor("--color-selected");
    const disabled = themeColor("--color-neutral");
    for (const [, id] of cases) {
      const wrapper = document.getElementById(id)!;
      for (const surface of wrapper.querySelectorAll(".tox-editor-header, .tox-toolbar-overlord, .tox-toolbar, .tox-statusbar")) {
        const style = getComputedStyle(surface);
        if (style.backgroundColor !== canvas || style.backgroundImage !== "none") failures.push(`${id} toolbar surface mismatch`);
      }
      for (const button of wrapper.querySelectorAll(".tox-tbtn")) {
        const style = getComputedStyle(button);
        const isDisabled = button.matches('.tox-tbtn--disabled, [aria-disabled="true"], :disabled');
        const isActive = button.matches(".tox-tbtn--active, .tox-tbtn--enabled");
        const foreground = isDisabled ? disabled : primary;
        if (style.color !== foreground) failures.push(`${id} toolbar button color mismatch`);
        for (const icon of button.querySelectorAll("svg")) {
          if (getComputedStyle(icon).fill !== foreground) failures.push(`${id} toolbar SVG fill mismatch`);
        }
        if (style.backgroundColor !== (!isDisabled && isActive ? selected : "rgba(0, 0, 0, 0)")) {
          failures.push(`${id} toolbar button background mismatch`);
        }
      }
    }
  }
  checkToolbars();
  for (const [index, id, selector] of cases) {
    const frame = frames[index];
    const reader = document.querySelector(`#${id} ${selector}`)!;
    for (const tag of ["h1", "h2", "h3", "h4", "p", "strong", "em", "u", "s", "mark", "a",
      "ul", "ol", "li", "blockquote", "pre", "code", "table", "th", "td", "hr"]) {
      const edited = frame.contentDocument!.querySelector(tag);
      const published = reader.querySelector(tag);
      if (!published) continue;
      if (!edited) { failures.push(`${id} missing ${tag}`); continue; }
      const actual = frame.contentWindow!.getComputedStyle(edited);
      const expected = getComputedStyle(published);
      if (tag === "pre") {
        const textStyle = getComputedStyle(published.querySelector("code") ?? published);
        for (const token of edited.querySelectorAll("span, code")) {
          const tokenStyle = frame.contentWindow!.getComputedStyle(token);
          for (const property of ["font-family", "font-size", "font-weight", "line-height", "color"]) {
            if (tokenStyle.getPropertyValue(property) !== textStyle.getPropertyValue(property)) {
              failures.push(`${id} code token ${property}: ${tokenStyle.getPropertyValue(property)} != ${textStyle.getPropertyValue(property)}`);
            }
          }
        }
      }
      for (const property of properties) {
        if (property === "border-top-color" && actual.borderTopWidth === "0px" && expected.borderTopWidth === "0px") continue;
        const a = actual.getPropertyValue(property);
        const b = expected.getPropertyValue(property);
        if (a !== b) failures.push(`${id} ${tag} ${property}: ${a} != ${b}`);
      }
    }
  }
  const releaseEditor = tinymce.get(frames[0].id.replace(/_ifr$/, ""));
  document.documentElement.dataset.theme = "dark";
  await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
  checkToolbars();
  for (const frame of frames) {
    if (frame.contentDocument!.documentElement.dataset.theme !== "dark") failures.push("Editor content did not switch to dark mode");
  }

  const blockMenu = document.querySelector<HTMLButtonElement>("#document .tox-tbtn--bespoke");
  blockMenu?.click();
  await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
  const menu = document.querySelector(".tox-tinymce-aux .tox-menu:not([aria-hidden=true])");
  const menuItem = menu?.querySelector(".tox-collection__item--active");
  if (!menu || getComputedStyle(menu).backgroundColor !== themeColor("--color-canvas")) failures.push("Block menu surface mismatch");
  if (menuItem && getComputedStyle(menuItem).backgroundColor !== themeColor("--color-selected")) failures.push("Block menu selection mismatch");
  blockMenu?.click();

  if (!releaseEditor) failures.push("Release editor unavailable");
  else {
    releaseEditor.execCommand("mceLink");
    await new Promise((resolve) => setTimeout(resolve, 100));
    const dialog = document.querySelector<HTMLElement>(".tox-dialog");
    const save = dialog?.querySelector<HTMLElement>(".tox-button:not(.tox-button--secondary)");
    if (!save) failures.push("Link dialog unavailable");
    else {
      const style = getComputedStyle(save);
      if (style.backgroundColor !== themeColor("--color-primary-solid")) failures.push("Dialog button color mismatch");
      if (!style.fontFamily.includes("YekanBakh")) failures.push("Dialog font mismatch");
      const field = dialog!.querySelector<HTMLInputElement>(".tox-textfield");
      field?.focus();
      if (!field || getComputedStyle(field).backgroundColor !== themeColor("--color-canvas")) failures.push("Focused dialog field surface mismatch");
    }
    document.querySelector<HTMLButtonElement>(".tox-dialog__header .tox-button")?.click();
  }
  document.getElementById("results")!.textContent = JSON.stringify({ passed: failures.length === 0, viewportWidth: innerWidth, failures }, null, 2);
}, 200);
