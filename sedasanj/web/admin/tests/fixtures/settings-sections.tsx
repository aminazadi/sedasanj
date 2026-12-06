import { ToastProvider } from "../../src/components/Toast";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "@cbi/web-shared/lib/theme";
import { AuthProvider } from "../../src/auth";
import { tokens } from "../../src/api";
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
  analysis_provider: "aiservice",
  analysis_chain: "",
  asr_ai_provider: "aiservice",
  call_asr_mode: "legacy",
  call_asr_profile: "jalase_negar",
  voicesanj_base_url: "https://ai.example.test",
  bifrost_api_key_configured: true,
  bifrost_base_url: "https://example.test",
};

const writes: Record<string, unknown>[] = [];
const actions: Array<{ path: string; method: string; body: unknown }> = [];
let totpEnabled = false;
const smsTemplate = { event_key: "sample", title: "رویداد آزمایشی", values: ["ORG"], template_id: 100, parameters: { NAME: "ORG" }, enabled: true };
const quickDemo = {
  enabled: false, smsir_api_key_configured: true, smsir_api_key_hint: "••••", smsir_base_url: "https://sms.example.test",
  smsir_template_id: 100, smsir_code_parameter: "CODE", otp_ttl_seconds: 120, otp_resend_seconds: 60,
  otp_max_attempts: 4, session_ttl_minutes: 15, max_duration_seconds: 60, max_calls_per_mobile: 2,
  max_total_minutes: 10, prompt_configured: false, prompt_url: null,
};
let savedCorrectionTests = 0;
let rejectWrite = false;
let gifts = { revision: 0, sedasanj_gib: 10, jalase_negar_gib: 1 };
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
  const method = init?.method ?? "GET";
  const body = typeof init?.body === "string" ? JSON.parse(init.body) : null;
  actions.push({ path: url, method, body });
  if (url.endsWith("/settings/storage-gifts")) {
    if (method === "PUT") {
      if (body.settings.revision !== gifts.revision) {
        return new Response(JSON.stringify({ error: { code: "conflict" } }), { status: 409 });
      }
      gifts = { ...body.settings, revision: gifts.revision + 1 };
    }
    return reply(gifts);
  }
  if (url.endsWith("/auth/totp")) return reply({ enabled: totpEnabled });
  if (url.endsWith("/auth/totp/setup")) return reply({ secret: "FIXTURE", uri: "otpauth://totp/fixture" });
  if (url.endsWith("/auth/totp/enable")) {
    totpEnabled = true;
    return reply({ enabled: true });
  }
  if (url.endsWith("/auth/totp/disable")) {
    totpEnabled = false;
    return reply({ enabled: false });
  }
  if (url.endsWith("/quick-demo/settings")) return reply(Object.assign(quickDemo, body));
  if (url.endsWith("/quick-demo/sms-test") || url.endsWith("/sms/templates/sample/test")) return reply({ status: "sent" });
  if (url.endsWith("/sms/templates")) return reply([smsTemplate]);
  if (url.endsWith("/sms/templates/sample")) return reply(Object.assign(smsTemplate, body));
  if (url.endsWith("/site-contact-settings")) return reply(body ?? { phone: "02112345678", trust_html: "" });
  if (url.endsWith("/site-scripts")) return reply(body ?? { public: { head: "", body: "" }, customer: { head: "", body: "" } });
  if (url.endsWith("/route-check")) return reply({ gateways: [], capabilities: [], ok: true });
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
  tokens.save({ access_token: `fixture.${btoa(JSON.stringify({ sub: "fixture", role: "super_admin" }))}.fixture`,
    refresh_token: "", token_type: "bearer", expires_in: 0 });
  createRoot(document.getElementById("root")!).render(<ThemeProvider><AuthProvider><BrowserRouter><div className="panel-shell min-h-screen"><main className="admin-main p-4"><ToastProvider><Settings /></ToastProvider></main></div></BrowserRouter></AuthProvider></ThemeProvider>);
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
  check(document.querySelector('.panel-toast-stack [role="alert"]')?.textContent?.includes("شناسه مدل را بررسی کنید."), "Save errors appear in a toast");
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
  const asr = form("تبدیل صوت");
  check(asr.querySelector<HTMLSelectElement>("#call-asr-profile")?.disabled, "Standard ASR does not edit VAD-only fields");
  button("+ تعریف مسیر اصلی").click();
  await tick();
  button("+ افزودن مسیر پشتیبان").click();
  await tick();
  asr.querySelector<HTMLButtonElement>('[aria-label="انتقال مسیر ۲ به بالا"]')!.click();
  await tick();
  button("ذخیره تبدیل صوت").click();
  await tick();
  const chain = writes.at(-1)?.asr_chain as Array<{ provider: string }>;
  check(chain[0].provider === "ninerouter_direct" && chain[1].provider === "aiservice", "Route order is sent to the API");

  navigate("سرویس‌های هوش مصنوعی");
  await tick();
  navigate("بررسی مسیرها");
  await tick();
  Array.from(form("بررسی مسیرها").querySelectorAll("button")).find((item) => visible(item) && item.textContent?.trim() === "بررسی مسیرها")!.click();
  await tick();
  check(actions.some(({ path, method }) => path.endsWith("/route-check") && method === "POST"), "Route check calls its endpoint");

  navigate("سامانه و سایت");
  await tick();
  button("فعال‌سازی ورود دومرحله‌ای").click();
  await tick();
  edit(document.querySelector<HTMLInputElement>("#totp-code")!, "۱۲۳۴۵۶");
  await tick();
  check(document.querySelector<HTMLInputElement>("#totp-code")!.checkValidity(), "Persian digits do not fail native OTP validation");
  button("تأیید و فعال‌سازی").click();
  await tick();
  check(actions.some(({ path, body }) => path.endsWith("/auth/totp/enable") && (body as { code: string }).code === "123456"), "OTP enable sends normalized code");
  edit(document.querySelector<HTMLInputElement>("#totp-password")!, "fixture-password");
  edit(document.querySelector<HTMLInputElement>("#totp-code")!, "۱۲۳۴۵۶");
  await tick();
  button("غیرفعال‌سازی").click();
  await tick();
  check(actions.some(({ path }) => path.endsWith("/auth/totp/disable")), "OTP disable calls the matching endpoint");

  navigate("تست سریع و پیامک");
  await tick();
  const demoPhone = document.querySelector<HTMLInputElement>('section[aria-labelledby="quick-demo-heading"] input[type="tel"]')!;
  edit(demoPhone, "۰۹۱۲۱۲۳۴۵۶۷");
  await tick();
  button("ارسال پیامک تست").click();
  await tick();
  check(actions.some(({ path, body }) => path.endsWith("/quick-demo/sms-test") && (body as { mobile: string }).mobile === "09121234567"), "Quick demo sends the chosen test recipient");
  button("ذخیره تنظیمات تست سریع").click();
  await tick();
  check(actions.some(({ path, method }) => path.endsWith("/quick-demo/settings") && method === "PATCH"), "Quick demo settings save independently");

  navigate("قالب‌های پیامک");
  await tick();
  const templateForm = form("رویداد آزمایشی");
  const parameters = templateForm.querySelector("textarea")!;
  edit(parameters, "FIRST=ORG\nSECOND=ORG");
  await tick();
  button("تازه‌سازی").click();
  await tick();
  check(parameters.value === "FIRST=ORG\nSECOND=ORG", "Refreshing SMS deliveries preserves template edits");
  edit(parameters, "FIRST=ORG=unexpected");
  await tick();
  button("ذخیره قالب").click();
  await tick();
  check(!actions.some(({ path, method }) => path.endsWith("/sms/templates/sample") && method === "PUT"), "Malformed template entries are rejected locally");
  edit(parameters, "FIRST=ORG");
  await tick();
  button("ذخیره قالب").click();
  await tick();
  check(actions.some(({ path, method }) => path.endsWith("/sms/templates/sample") && method === "PUT"), "SMS template saves with valid parameters");
  edit(document.querySelector<HTMLInputElement>('section[aria-labelledby="sms-templates-heading"] input[type="tel"]')!, "09121234567");
  await tick();
  button("ارسال آزمایشی").click();
  await tick();
  check(actions.some(({ path }) => path.endsWith("/sms/templates/sample/test")), "SMS test uses the saved template endpoint");

  navigate("محتوای سایت");
  await tick();
  edit(document.querySelector<HTMLInputElement>('section[aria-labelledby="site-contact-heading"] input[type="tel"]')!, "۰۲۱۸۷۶۵۴۳۲۱");
  await tick();
  button("ذخیره تنظیمات سایت").click();
  await tick();
  check(actions.some(({ path, method, body }) => path.endsWith("/site-contact-settings") && method === "PATCH"
    && (body as { phone: string }).phone === "02187654321"), "Footer saves normalized phone");

  navigate("اسکریپت‌های سایت");
  await tick();
  const scripts = document.querySelector('section[aria-labelledby="site-scripts-heading"]')!;
  edit(scripts.querySelector("textarea")!, "<script></script>");
  edit(scripts.querySelector<HTMLInputElement>('input[type="password"]')!, "fixture-password");
  edit(scripts.querySelector<HTMLInputElement>('input[autocomplete="one-time-code"]')!, "۱۲۳۴۵۶");
  await tick();
  button("ذخیره اسکریپت‌ها").click();
  await tick();
  check(actions.some(({ path, method, body }) => path.endsWith("/site-scripts") && method === "PUT"
    && (body as { totp_code: string }).totp_code === "123456"), "Script changes use normalized verification and the proper endpoint");

  navigate("ظاهر برنامه");
  await tick();
  check(document.querySelector('[role="radiogroup"][aria-label="ظاهر برنامه"]'), "Appearance has its own theme controls");

  navigate("فضای هدیه");
  await tick();
  check(new URL(location.href).searchParams.get("tab") === "storage-gifts", "Storage gift settings have a canonical URL");
  const giftSection = document.querySelector('section[aria-labelledby="storage-gifts-heading"]')!;
  const [organizationGift, personalGift, reason, password, code] = giftSection.querySelectorAll("input");
  check(organizationGift.value === "10" && personalGift.value === "1", "Server gift values appear independently");
  edit(organizationGift, "۱۲");
  edit(reason, "تنظیم ظرفیت آزمایشی");
  edit(password, "fixture-password");
  edit(code, "۱۲۳۴۵۶");
  await tick();
  button("ذخیرهٔ فضای هدیه").click();
  await tick();
  const giftWrite = actions.find(({ path, method }) => path.endsWith("/storage-gifts") && method === "PUT");
  check(giftWrite && JSON.stringify((giftWrite.body as { settings: unknown }).settings) ===
    '{"revision":0,"sedasanj_gib":12,"jalase_negar_gib":1}', "Storage saves its own version and capacities");
  check((giftWrite!.body as { totp_code: string }).totp_code === "123456", "Storage saves normalized proof");
  check(password.value === "" && code.value === "", "Storage clears verification fields after saving");
  gifts = { ...gifts, revision: 2, sedasanj_gib: 15 };
  edit(organizationGift, "13");
  edit(reason, "تنظیم ظرفیت آزمایشی");
  edit(password, "fixture-password");
  await tick();
  button("ذخیرهٔ فضای هدیه").click();
  await tick();
  check(giftSection.querySelector("fieldset")?.disabled, "A stale revision blocks another save until refresh");
  button("دریافت آخرین تنظیمات").click();
  await tick();
  check(giftSection.querySelector("input")?.value === "15", "Refresh adopts the new server revision");
  check(document.documentElement.scrollWidth <= innerWidth + 1, "Storage gift settings fit the viewport");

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
