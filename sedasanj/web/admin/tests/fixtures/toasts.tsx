import React, { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, useNavigate } from "react-router-dom";
import { ToastProvider, useToast } from "../../src/components/Toast";
import TokenPackages from "../../src/pages/TokenPackages";
import "../../src/index.css";

const root = createRoot(document.getElementById("root")!);
const pause = () => new Promise((resolve) => window.setTimeout(resolve, 20));
const check = (condition: unknown, message: string) => { if (!condition) throw new Error(message); };
const search = (text: string) => [...document.querySelectorAll("button")].find((button) => button.textContent === text);
const stack = () => document.querySelector(".admin-toast-stack")!;
const toasts = () => [...stack().querySelectorAll(".admin-toast")];
async function until(condition: () => unknown, message: string) {
  for (let attempt = 0; attempt < 100; attempt++) {
    if (condition()) return;
    await pause();
  }
  throw new Error(message);
}

let packages: unknown[] = [];
let failed = true;
window.fetch = async (input, init) => {
  if (String(input) !== "/v1/admin/token-packages") throw new Error("Unexpected request");
  if (init?.method !== "POST") return Response.json(packages);
  if (failed) {
    return Response.json({ error: { code: "invalid_request", message: "نام بسته را بررسی کنید." } }, { status: 400 });
  }
  packages = [{ id: "token-package", ...JSON.parse(String(init.body)) }];
  return Response.json(packages[0], { status: 201 });
};

function TestActions() {
  const notify = useToast();
  const navigate = useNavigate();
  return <>
    <button type="button" onClick={() => {
      notify("راهنما", "info");
      notify("هشدار", "warning");
      notify("هشدار", "warning");
      navigate("/after-operation");
    }}>اعلان‌ها</button>
    <TokenPackages />
  </>;
}

root.render(<StrictMode><BrowserRouter><ToastProvider><TestActions /></ToastProvider></BrowserRouter></StrictMode>);

async function run() {
  await until(() => search("بسته توکن جدید"), "Token packages did not load");
  search("بسته توکن جدید")!.click();
  await until(() => document.querySelector("dialog:modal"), "Create dialog did not open");
  const dialog = document.querySelector<HTMLDialogElement>("dialog:modal")!;
  const input = dialog.querySelector("input")!;
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")!.set!.call(input, "بسته آزمایشی");
  input.dispatchEvent(new Event("input", { bubbles: true }));
  await pause();
  dialog.querySelector("form")!.requestSubmit();
  await until(() => stack().querySelector('[data-tone="error"] [role="alert"]')?.textContent?.includes("نام بسته"), "API failure did not produce an error toast");
  check(dialog.contains(stack()), "Toast must belong to the active dialog's top layer");
  check(input.value === "بسته آزمایشی", "Failure must preserve the draft");
  const close = stack().querySelector("button")!;
  const bounds = close.getBoundingClientRect();
  check(close.contains(document.elementFromPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2)), "Modal toast must be visible and clickable");
  close.click();
  await until(() => toasts().length === 0, "Dismiss did not remove the error toast");
  dialog.querySelector("form")!.requestSubmit();
  await until(() => toasts().length === 1, "A failed retry must show the same error again");
  stack().querySelector("button")!.click();

  failed = false;
  dialog.querySelector("form")!.requestSubmit();
  await until(() => !dialog.open && toasts()[0]?.textContent?.includes("بستهٔ توکن ایجاد شد"), "Successful retry must close the dialog and show success");
  check(!dialog.contains(stack()), "Toast must return to the page after closing the dialog");
  check(document.querySelector("tbody")?.textContent?.includes("بسته آزمایشی"), "New package must be listed");

  search("اعلان‌ها")!.click();
  await until(() => toasts().length === 3, "Concurrent notifications must stack and suppress duplicates");
  check(location.pathname === "/after-operation", "Navigation must preserve the notifications");
  const position = stack().getBoundingClientRect();
  check(position.left >= 0 && position.left <= 24 && position.top >= 0 && position.top <= 24, "Notifications must sit at the top left");
  document.documentElement.dataset.theme = "dark";
  await pause();
  check(getComputedStyle(toasts()[0]).getPropertyValue("--toast-accent").trim() === "#86efac", "Toast must use the dark theme");
}
run().then(() => { document.getElementById("results")!.textContent = JSON.stringify({ passed: true }); })
  .catch((error) => { document.getElementById("results")!.textContent = JSON.stringify({ passed: false, error: String(error) }); });
