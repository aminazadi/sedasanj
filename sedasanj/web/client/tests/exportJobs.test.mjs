import assert from "node:assert/strict";
import test from "node:test";
import {
  downloadName,
  expiryLabel,
  formatBytes,
  isActive,
  progressPercent,
  statusLabel,
} from "../src/lib/exportJobs.mjs";
import { exportErrorMessage } from "../src/lib/exportErrors.mjs";

test("status labels fall back to the raw status", () => {
  assert.equal(statusLabel("running"), "در حال آماده‌سازی");
  assert.equal(statusLabel("unknown"), "unknown");
});

test("only queued and running jobs are active", () => {
  assert.equal(isActive({ status: "queued" }), true);
  assert.equal(isActive({ status: "running" }), true);
  assert.equal(isActive({ status: "succeeded" }), false);
  assert.equal(isActive({ status: "expired" }), false);
});

test("progress never claims completion before the artifact exists", () => {
  assert.equal(progressPercent({ status: "succeeded", progress_done: 1, progress_total: 2 }), 100);
  assert.equal(progressPercent({ status: "running", progress_done: 99, progress_total: 100 }), 99);
  assert.equal(progressPercent({ status: "running", progress_done: 50, progress_total: 100 }), 50);
  assert.equal(progressPercent({ status: "running", progress_done: 0, progress_total: 0 }), 5);
  assert.equal(progressPercent({ status: "queued", progress_done: 0, progress_total: 0 }), 0);
});

test("byte sizes are human readable", () => {
  assert.equal(formatBytes(null), "—");
  assert.equal(formatBytes(512), "512 B");
  assert.equal(formatBytes(2048), "2.0 KB");
  assert.equal(formatBytes(15 * 1024 * 1024), "15 MB");
  assert.equal(formatBytes(2.5 * 1024 ** 3), "2.5 GB");
});

test("retention label is empty without a date and relative with one", () => {
  const now = new Date("2026-12-20T12:00:00Z");
  assert.equal(expiryLabel(null, now), "");
  assert.equal(expiryLabel("2026-12-20T18:00:00Z", now), "6 ساعت");
  assert.equal(expiryLabel("2026-12-23T12:00:00Z", now), "3 روز");
  assert.equal(expiryLabel("2026-12-19T12:00:00Z", now), "منقضی");
});

test("download name prefers the server filename", () => {
  assert.equal(downloadName({ filename: "calls.zip" }, "calls"), "calls.zip");
  assert.equal(downloadName({ filename: null }, "meetings"), "sedasanj-meetings.zip");
});

test("error messages are Persian and fall back safely", () => {
  assert.match(exportErrorMessage("export_too_large"), /سقف/);
  assert.equal(exportErrorMessage("made_up", "پیش‌فرض"), "پیش‌فرض");
  assert.match(exportErrorMessage(null), /دوباره تلاش/);
});
