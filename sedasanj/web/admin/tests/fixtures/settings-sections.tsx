import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "@cbi/web-shared/lib/theme";
import Settings from "../../src/pages/Settings";
import "../../src/index.css";

const saved = {
  assistant_provider: "aiservice",
  assistant_enabled_tools: ["get_current_time"],
  assistant_instructions: "Saved instructions",
  call_asr_fallback_models: [],
  audio_denoiser_models: [],
  audio_enhancement_models: [],
  correction_provider: "aiservice",
  correction_enabled: true,
  correction_mode: "two_stage",
  correction_max_uncertain_ratio: 0.25,
  correction_timeout_seconds: 1800,
  correction_max_retries: 3,
  correction_audio_models: ["asr-example"],
  correction_text_models: ["chat-example"],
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
  const match = Array.from(document.querySelectorAll<HTMLElement>("button, nav a")).find((item) =>
    visible(item) && item.textContent?.trim() === label);
  if (!match) throw new Error(`Button missing: ${label}`);
  return match;
}
function navigate(label: string) {
  const select = Array.from(document.querySelectorAll<HTMLSelectElement>("#mobile-settings-group, #mobile-settings-section"))
    .find((field) => visible(field) && Array.from(field.options).some((option) => option.text.split(" · ")[0] === label));
  if (!select) {
    button(label).click();
    return;
  }
  const option = Array.from(select.options).find((item) => item.text.split(" · ")[0] === label)!;
  select.value = option.value;
  select.dispatchEvent(new Event("change", { bubbles: true }));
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
  createRoot(document.getElementById("root")!).render(<ThemeProvider><BrowserRouter><div className="panel-shell min-h-screen"><main className="admin-main p-4"><Settings /></main></div></BrowserRouter></ThemeProvider>);
  await tick();
  const meeting = form("صورت‌جلسه");
  const meetingPrompt = Array.from(meeting.querySelectorAll("textarea")).find(visible)!;
  check(meetingPrompt.value === "Saved meeting prompt", "Legacy URL opens the meeting prompt in context");
  check(!Array.from(meeting.querySelectorAll("input")).some((input) => visible(input) && input.value === "200"),
    "Registration and rewards must be separate from meeting generation");
  edit(meetingPrompt, "Draft meeting prompt");
  await tick();
  const mobileSection = document.querySelector<HTMLSelectElement>("#mobile-settings-section")!;
  check(visible(mobileSection) ? mobileSection.selectedOptions[0].text.includes("ذخیره‌نشده")
    : button("صورت‌جلسه").querySelector('[aria-label="تغییرات ذخیره‌نشده"]'), "Navigation marks the draft");
  const saveBar = meeting.querySelector(".settings-save-bar")!;
  check(saveBar.getBoundingClientRect().bottom <= innerHeight + 1, "The save bar remains in reach on a long form");

  navigate("ثبت‌نام و اعتبار");
  await tick();
  const jalase = form("ثبت‌نام و اعتبار");
  const reward = Array.from(jalase.querySelectorAll("input")).find((input) => visible(input) && input.value === "200")!;
  edit(reward, "300");
  await tick();
  button("ذخیره ثبت‌نام و اعتبار").click();
  await tick();
  check(JSON.stringify(writes[0]) === '{"jalase_invite_tokens":300}', "Save includes only the selected section");

  navigate("صورت‌جلسه");
  await tick();
  check(meetingPrompt.value === "Draft meeting prompt", "Draft survives another section's save");
  check(new URL(location.href).searchParams.get("tab") === "meeting", "Canonical section is in the URL");
  check(!new URL(location.href).searchParams.has("capability"), "Old capability query is removed on navigation");

  navigate("پردازش صوت و تماس");
  await tick();
  navigate("تصحیح متن");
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

  navigate("دستیار و دانش");
  await tick();
  const assistant = form("دستیار سازمانی");
  check(visible(assistant.querySelector("#assistant-model")!), "The assistant model is visible");
  check(Array.from(assistant.querySelectorAll('[role="switch"]')).some(visible), "Assistant tools are visible with its model");
  const lastTool = assistant.querySelector<HTMLButtonElement>('[role="switch"][aria-label="تاریخ و زمان فعلی"]')!;
  const replacementTool = assistant.querySelector<HTMLButtonElement>('[role="switch"][aria-label="جست‌وجوی تماس‌ها"]')!;
  check(lastTool.disabled, "The last assistant tool cannot be removed");
  replacementTool.click();
  await tick();
  check(!lastTool.disabled, "An assistant tool can be replaced");
  lastTool.click();
  await tick();
  check(replacementTool.disabled, "The new last assistant tool is protected");
  check(Array.from(assistant.querySelectorAll("label.label")).filter(visible).every((label) =>
    Boolean((label as HTMLLabelElement).control)), "Visible field labels are associated with their controls");
  check(document.documentElement.scrollWidth <= innerWidth + 1, "Settings fit the viewport");
  check(document.documentElement.dataset.theme === (innerWidth < 600 ? "dark" : "light"), "The saved theme applies");

  navigate("سرویس‌های هوش مصنوعی");
  await tick();
  navigate("Bifrost");
  await tick();
  const bifrost = form("Bifrost");
  const secret = bifrost.querySelector<HTMLInputElement>("#bifrost-api-key")!;
  edit(secret, "fixture-key");
  await tick();
  button("ذخیره Bifrost").click();
  await tick();
  check(JSON.stringify(writes[2]) === '{"bifrost_api_key":"fixture-key"}', "Bifrost saves only its pending credential");
  check(secret.value === "", "Saved credential is cleared from the form");

  for (const [group, sections] of [
    ["پردازش صوت و تماس", ["تبدیل صوت", "آماده‌سازی صوت", "تشخیص گویندگان", "تحلیل مکالمه", "تحلیل لحن", "مربی ارتباط با مشتری"]],
    ["دستیار و دانش", ["هوشیار عمومی", "تصمیم‌گیری", "بازیابی برداری"]],
    ["جلسه‌نگار", ["صورت‌جلسه", "ثبت‌نام و اعتبار"]],
    ["سرویس‌های هوش مصنوعی", ["AISERVICE", "9Router", "ظرفیت پردازش", "بررسی مسیرها"]],
  ] as const) {
    navigate(group);
    await tick();
    for (const section of sections) {
      navigate(section);
      await tick();
      form(section);
      check(visible(mobileSection) ? mobileSection.selectedOptions[0].text.split(" · ")[0] === section
        : button(section).getAttribute("aria-current") === "page", `Active navigation for ${section}`);
      check(document.documentElement.scrollWidth <= innerWidth + 1, `No horizontal clipping in ${section}`);
    }
  }

  navigate("پردازش صوت و تماس");
  await tick();
  navigate("تصحیح متن");
  await tick();
}

run().then(() => {
  document.getElementById("results")!.textContent = JSON.stringify({ passed: true });
}).catch((error: Error) => {
  document.getElementById("results")!.textContent = JSON.stringify({ passed: false, error: error.message });
});
