import React, { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, useNavigate } from "react-router-dom";
import { ToastProvider } from "@cbi/web-shared/components/Toast";
import TaskCreateDialog from "../../../client/src/components/TaskCreateDialog";
import "../../../client/src/index.css";

let fail = true;
window.fetch = async (input, options) => {
  if (input !== "/v1/tasks" || options?.method !== "POST") throw new Error("Unexpected request");
  if (fail) return Response.json({ error: { code: "task_version_conflict", message: "Conflict" } }, { status: 409 });
  return Response.json({ id: "new-task", ...JSON.parse(String(options.body)) }, { status: 201 });
};

function UserPanel() {
  const [open, setOpen] = useState(true);
  const navigate = useNavigate();
  return open ? <TaskCreateDialog callId="fixture-call" onCancel={() => setOpen(false)} onCreated={() => {
    setOpen(false);
    navigate("/tasks");
  }} /> : <main>کارها</main>;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode><BrowserRouter><ToastProvider><UserPanel /></ToastProvider></BrowserRouter></StrictMode>,
);

const pause = () => new Promise((resolve) => setTimeout(resolve, 25));
async function until<T>(get: () => T | undefined | null | false, message: string): Promise<T> {
  for (let attempt = 0; attempt < 100; attempt++) {
    const value = get();
    if (value) return value;
    await pause();
  }
  throw new Error(message);
}

async function verify() {
  const dialog = await until(() => document.querySelector<HTMLDialogElement>("dialog:modal"), "Task form did not open");
  const input = dialog.querySelector("input")!;
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")!.set!.call(input, "پیگیری نمونه");
  input.dispatchEvent(new Event("input", { bubbles: true }));
  await pause();
  dialog.querySelector("form")!.requestSubmit();
  const error = await until(
    () => dialog.querySelector('[data-tone="error"] [role="alert"]'),
    "The task error must appear as a toast above the native modal",
  );
  if (!error.textContent?.includes("نسخه تازه را دریافت")) throw new Error("Missing localized error");
  if (input.value !== "پیگیری نمونه") throw new Error("Failed submit discarded the draft");
  const dismiss = dialog.querySelector<HTMLButtonElement>(".panel-toast button")!;
  const rect = dismiss.getBoundingClientRect();
  if (!dismiss.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2))) {
    throw new Error("The toast is not visible above the dialog backdrop");
  }
  dismiss.click();
  await until(() => !dialog.querySelector(".panel-toast"), "The toast could not be dismissed");

  fail = false;
  dialog.querySelector("form")!.requestSubmit();
  const success = await until(
    () => location.pathname === "/tasks" && document.querySelector('[data-tone="success"]'),
    "Navigation discarded the task success toast",
  );
  if (!success.textContent?.includes("کار جدید ثبت شد.")) throw new Error("Missing task confirmation");
}

verify().then(() => { document.getElementById("results")!.textContent = JSON.stringify({ passed: true }); })
  .catch((error) => { document.getElementById("results")!.textContent = JSON.stringify({ passed: false, error: String(error) }); });
