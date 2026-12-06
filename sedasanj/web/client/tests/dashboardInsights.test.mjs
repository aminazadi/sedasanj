import assert from "node:assert/strict";
import test from "node:test";
import { buildSignals, groupActions, relativeChange, summarize } from "../src/components/dashboard/dashboardInsights.mjs";

const rate = (value, change) => ({ value, change, numerator: 0, denominator: 0 });
const baseCards = {
  total_calls: 120,
  explicit_wins: 0,
  previous_explicit_wins: 0,
  ai_win_rate: rate(null, null),
  answer_rate: rate(null, null),
  satisfaction_rate: rate(null, null),
  follow_up_sla_rate: rate(null, null),
  quality_score: null,
  previous_quality_score: null,
  revenue: 0,
  previous_revenue: 0,
  currency: null,
};

test("relative change needs a positive previous value", () => {
  assert.equal(relativeChange(118, 100), 18);
  assert.equal(relativeChange(5, 0), null);
  assert.equal(relativeChange(null, 10), null);
});

test("signals skip metrics without a comparable previous period", () => {
  const signals = buildSignals({ ...baseCards, explicit_wins: 118, previous_explicit_wins: 100, answer_rate: rate(87, -3.1) });
  assert.deepEqual(signals.map((item) => [item.key, item.change, item.significant]), [["wins", 18, true], ["answer_rate", -3.1, true]]);
});

test("revenue counts only for managers with CRM currency", () => {
  const cards = { ...baseCards, revenue: 150, previous_revenue: 100, currency: "IRT" };
  assert.ok(buildSignals(cards).some((item) => item.key === "revenue"));
  assert.ok(!buildSignals(cards, { operator: true }).some((item) => item.key === "revenue"));
});

test("summary separates the strongest improvement and decline", () => {
  const cards = {
    ...baseCards,
    explicit_wins: 118,
    previous_explicit_wins: 100,
    answer_rate: rate(87, -3.1),
    satisfaction_rate: rate(81, 6),
    follow_up_sla_rate: rate(87, -9),
  };
  assert.deepEqual(summarize(cards), {
    empty: false,
    message: null,
    highlights: [
      { key: "wins", direction: "up", text: "فروش ۱۸٪ رشد کرد" },
      { key: "answer_rate", direction: "down", text: "نرخ پاسخ‌دهی ۳٫۱ واحد افت کرد" },
    ],
  });
});

test("summary reports a steady or unknown period honestly", () => {
  const steady = summarize({ ...baseCards, answer_rate: rate(90, 0.4) });
  assert.match(steady.message, /تغییر چشمگیری/);
  assert.deepEqual(steady.highlights, []);
  const unknown = summarize(baseCards);
  assert.equal(unknown.empty, false);
  assert.match(unknown.message, /۱۲۰ تماس/);
  const empty = summarize({ ...baseCards, total_calls: 0, explicit_wins: 0, previous_explicit_wins: 10 });
  assert.deepEqual(empty, { empty: true, message: "در این بازه هنوز تماسی ثبت نشده است.", highlights: [] });
});

test("summary handles a single direction and respects the operator scope", () => {
  const cards = {
    ...baseCards,
    answer_rate: rate(87, -3.1),
    currency: "IRT",
    revenue: 150,
    previous_revenue: 100,
  };
  assert.deepEqual(summarize(cards).highlights.map(({ key }) => key), ["revenue", "answer_rate"]);
  assert.deepEqual(summarize(cards, { operator: true }).highlights.map(({ key }) => key), ["answer_rate"]);
});

test("action groups put urgent types first, then business priority, then size", () => {
  const groups = groupActions([
    { type: "needs_review", severity: "normal" },
    { type: "needs_review", severity: "normal" },
    { type: "needs_review", severity: "normal" },
    { type: "angry_customer", severity: "normal" },
    { type: "overdue_follow_up", severity: "high" },
    { type: "overdue_follow_up", severity: "high" },
    { type: "overdue_follow_up", severity: "high" },
    { type: "hot_opportunity", severity: "high" },
    { type: "custom_alert", severity: "normal" },
    { type: "custom_alert", severity: "normal" },
  ]);
  assert.deepEqual(groups.map((group) => [group.type, group.count]), [["hot_opportunity", 1], ["overdue_follow_up", 3], ["angry_customer", 1], ["custom_alert", 2], ["needs_review", 3]]);
});
