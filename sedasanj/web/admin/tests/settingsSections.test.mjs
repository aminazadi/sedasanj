import assert from "node:assert/strict";
import test from "node:test";
import { mergeSettingsDraft, resolveSettingsSection, settingsPatch } from "../src/pages/settings/sections.ts";

test("legacy model links resolve to the intended capability", () => {
  assert.equal(resolveSettingsSection(new URLSearchParams("tab=models&capability=meeting")), "meeting");
  assert.equal(resolveSettingsSection(new URLSearchParams("tab=models&capability=unknown")), "asr");
  assert.equal(resolveSettingsSection(new URLSearchParams("tab=prompts")), "analysis");
  assert.equal(resolveSettingsSection(new URLSearchParams("tab=correction")), "correction");
});

test("each capability submits only its own changes, including explicit clears", () => {
  const baseline = {
    meeting_prompt: "Previous prompt", meeting_provider: "aiservice", jalase_invite_tokens: 20,
    chat_model: "model", assistant_enabled_tools: ["get_current_time"], assistant_instructions: "Previous",
    call_asr_telephony_threshold: 0.35, asr_chain: "[]",
  };
  const draft = {
    ...baseline, meeting_prompt: "", meeting_provider: "bifrost_direct", jalase_invite_tokens: 40,
    assistant_enabled_tools: [], assistant_instructions: "New", call_asr_telephony_threshold: null,
  };
  assert.deepEqual(settingsPatch("meeting", draft, baseline), { meeting_prompt: "", meeting_provider: "bifrost_direct" });
  assert.deepEqual(settingsPatch("jalase", draft, baseline), { jalase_invite_tokens: 40 });
  assert.deepEqual(settingsPatch("assistant", draft, baseline), { assistant_instructions: "New", assistant_enabled_tools: [] });
  assert.deepEqual(settingsPatch("asr", draft, baseline), { call_asr_telephony_threshold: null });
});

test("chain updates send an array and unchanged chains are omitted", () => {
  const step = { provider: "bifrost_direct", model: "openai/example" };
  const baseline = { analysis_chain: JSON.stringify([step]) };
  assert.deepEqual(settingsPatch("analysis", { analysis_chain: "[]" }, baseline), { analysis_chain: [] });
  assert.deepEqual(settingsPatch("analysis", { analysis_chain: JSON.stringify([step], null, 2) }, baseline), {});
  assert.deepEqual(settingsPatch("analysis", { analysis_chain: JSON.stringify([step]) }, { analysis_chain: "" }), {
    analysis_chain: [step],
  });
});

test("a save preserves edits in another section and edits made while the request is pending", () => {
  const baseline = { assistant_instructions: "Old", correction_prompt: "Old", jalase_invite_tokens: 20 };
  const submitted = { ...baseline, correction_prompt: "Sent", assistant_instructions: "Unsaved" };
  const current = { ...submitted, correction_prompt: "Edited during save" };
  const saved = { ...baseline, correction_prompt: "Sent", jalase_invite_tokens: 40 };
  assert.deepEqual(mergeSettingsDraft(current, submitted, baseline, saved, { correction_prompt: "Sent" }), {
    correction_prompt: "Edited during save", assistant_instructions: "Unsaved", jalase_invite_tokens: 40,
  });
});

test("local ASR and incoming summary have independent URL and PATCH state", () => {
  const step = { provider: "openai_direct", model: "example" };
  const asr = { asr_ai_provider: "local", asr_model: "tinyasr-en-fa-v1" };
  const draft = { ...asr, contact_summary_include_notes: false, contact_summary_chain: JSON.stringify([step]) };
  assert.equal(resolveSettingsSection(new URLSearchParams("tab=contact_summary")), "contact_summary");
  assert.deepEqual(settingsPatch("asr", draft, {}), asr);
  assert.deepEqual(settingsPatch("contact_summary", draft, {}), {
    contact_summary_include_notes: false, contact_summary_chain: [step],
  });
});
