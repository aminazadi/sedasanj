import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "@cbi/web-shared/lib/theme";
import Settings from "../../src/pages/Settings";
import "../../src/index.css";

const saved = {
  assistant_provider: "aiservice",
  assistant_enabled_tools: [],
  assistant_instructions: "Saved instructions",
  call_asr_fallback_models: [],
  audio_denoiser_models: [],
  audio_enhancement_models: [],
  correction_provider: "aiservice",
  correction_audio_models: [],
  correction_text_models: ["example"],
  correction_prompt: "Existing shared correction prompt",
  bifrost_correction_models: [],
  ninerouter_correction_models: [],
  prompt_version: "extract-fa-v3",
  prompt_versions: ["extract-fa-v3"],
  meeting_provider: "aiservice",
  meeting_prompt: "Saved meeting prompt",
  jalase_invite_tokens: 200,
  analysis_concurrency: 2,
  bifrost_api_key_configured: true,
  bifrost_base_url: "https://example.test",
};

const writes: Record<string, unknown>[] = [];
let savedCorrectionTests = 0;
let rejectWrite = false;
window.fetch = async (input, init) => {
  const url = String(input);
  const reply = (value: unknown) => new Response(JSON.stringify(value));
  if (url.endsWith("/v1/admin/settings")) {
    if (init?.method === "PATCH") {
      const patch = JSON.parse(String(init.body));
      if (rejectWrite) return new Response(JSON.stringify({
        error: { code: "invalid_request", message: "شناسه مدل را بررسی کنید." },
      }), { status: 422 });
      writes.push(patch);
      Object.assign(saved, patch);
    }
    return reply(saved);
  }
  if (url.endsWith("/v1/admin/settings/test-correction")) {
    if (init?.body) throw new Error("The correction test must use saved settings");
    savedCorrectionTests++;
    return reply({ status: "succeeded", stages: [] });
  }
  if (url.includes("/assistant/knowledge-status")) {
    return reply({ ready: 2, pending: 0, failed: 0, chunks: 4 });
  }
  return reply([]);
};

const tick = () => new Promise((resolve) => setTimeout(resolve, 55));
function check(condition: unknown, message: string) {
  if (!condition) throw new Error(message);
}
function visible(element: Element) {
  return element.getClientRects().length > 0;
}
function button(label: string) {
  const match = Array.from(document.querySelectorAll("button")).find((item) =>
    visible(item) && item.textContent?.trim() === label);
  if (!match) throw new Error(`Button missing: ${label}`);
  return match;
}
function form(label: string) {
  const match = document.querySelector<HTMLFormElement>(`form[aria-label="${label}"]`);
  if (!match || !visible(match)) throw new Error(`Form missing: ${label}`);
  return match;
}
function edit(field: HTMLInputElement | HTMLTextAreaElement, value: string) {
  const prototype = field instanceof HTMLInputElement ? HTMLInputElement.prototype : HTMLTextAreaElement.prototype;
  Object.getOwnPropertyDescriptor(prototype, "value")!.set!.call(field, value);
  field.dispatchEvent(new Event("input", { bubbles: true }));
}

async function run() {
  const initial = new URL(location.href);
  initial.searchParams.set("tab", "models");
  initial.searchParams.set("capability", "meeting");
  history.replaceState(null, "", initial);
  localStorage.setItem("sedasanj:theme-mode", innerWidth < 600 ? "dark" : "light");
  createRoot(document.getElementById("root")!).render(<ThemeProvider><BrowserRouter><Settings /></BrowserRouter></ThemeProvider>);
  await tick();
  const meeting = form("صورت‌جلسه");
  const meetingPrompt = Array.from(meeting.querySelectorAll("textarea")).find(visible)!;
  check(meetingPrompt.value === "Saved meeting prompt", "Legacy URL opens the meeting prompt in context");
  check(!Array.from(meeting.querySelectorAll("input")).some((input) => visible(input) && input.value === "200"),
    "Registration and rewards must be separate from meeting generation");
  edit(meetingPrompt, "Draft meeting prompt");
  await tick();

  button("ثبت‌نام و اعتبار").click();
  await tick();
  const jalase = form("ثبت‌نام و اعتبار");
  const reward = Array.from(jalase.querySelectorAll("input")).find((input) => visible(input) && input.value === "200")!;
  edit(reward, "300");
  await tick();
  button("ذخیره ثبت‌نام و اعتبار").click();
  await tick();
  check(JSON.stringify(writes[0]) === '{"jalase_invite_tokens":300}', "Save includes only the selected section");

  button("صورت‌جلسه").click();
  await tick();
  check(meetingPrompt.value === "Draft meeting prompt", "Draft survives another section's save");
  check(new URL(location.href).searchParams.get("tab") === "meeting", "Canonical section is in the URL");
  check(!new URL(location.href).searchParams.has("capability"), "Old capability query is removed on navigation");

  button("پردازش صوت و تماس").click();
  await tick();
  button("تصحیح متن").click();
  await tick();
  const correction = form("تصحیح متن");
  const prompt = correction.querySelector<HTMLTextAreaElement>("#correction-prompt-in-settings")!;
  edit(prompt, "Updated shared correction prompt");
  await tick();
  button("آزمایش واقعی مسیر تصحیح").click();
  await tick();
  check(savedCorrectionTests === 1 && writes.length === 1, "Correction test is separate from saving");
  rejectWrite = true;
  button("ذخیره تصحیح متن").click();
  await tick();
  check(correction.textContent?.includes("شناسه مدل را بررسی کنید."), "Save errors appear in the active section");
  check(prompt.value === "Updated shared correction prompt", "Rejected save preserves the correction draft");
  rejectWrite = false;
  button("ذخیره تصحیح متن").click();
  await tick();
  check(JSON.stringify(writes[1]) === '{"correction_prompt":"Updated shared correction prompt"}',
    "Correction saves its shared prompt in the same section");

  button("دستیار و دانش").click();
  await tick();
  const assistant = form("دستیار سازمانی");
  check(visible(assistant.querySelector("#assistant-model")!), "The assistant model is visible");
  check(Array.from(assistant.querySelectorAll('[role="switch"]')).some(visible), "Assistant tools are visible with its model");
  check(document.documentElement.scrollWidth <= innerWidth + 1, "Settings fit the viewport");
  check(document.documentElement.dataset.theme === (innerWidth < 600 ? "dark" : "light"), "The saved theme applies");

  button("سرویس‌های هوش مصنوعی").click();
  await tick();
  button("Bifrost").click();
  await tick();
  const bifrost = form("Bifrost");
  const secret = bifrost.querySelector<HTMLInputElement>("#bifrost-api-key")!;
  edit(secret, "fixture-key");
  await tick();
  button("ذخیره Bifrost").click();
  await tick();
  check(JSON.stringify(writes[2]) === '{"bifrost_api_key":"fixture-key"}', "Bifrost saves only its pending credential");
  check(secret.value === "", "Saved credential is cleared from the form");
}

run().then(() => {
  document.getElementById("results")!.textContent = JSON.stringify({ passed: true });
}).catch((error: Error) => {
  document.getElementById("results")!.textContent = JSON.stringify({ passed: false, error: error.message });
});
