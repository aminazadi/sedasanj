interface InstallPrompt extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export function createPanelInstall(browser: Window) {
  const display = browser.matchMedia("(display-mode: standalone), (display-mode: fullscreen), (display-mode: minimal-ui), (display-mode: window-controls-overlay)");
  const listeners = new Set<() => void>();
  let installed = false;
  let pending: InstallPrompt | undefined;
  const notify = () => listeners.forEach(listener => listener());
  const snapshot = () => {
    if (installed || display.matches || (browser.navigator as Navigator & { standalone?: boolean }).standalone) return "hidden";
    return pending ? "ready" : "manual";
  };

  browser.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    pending = event as InstallPrompt;
    notify();
  });
  browser.addEventListener("appinstalled", () => {
    installed = true;
    pending = undefined;
    notify();
  });
  display.addEventListener("change", notify);

  return {
    snapshot,
    subscribe(listener: () => void) {
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    async install() {
      const prompt = pending;
      if (!prompt) return "manual";
      pending = undefined;
      notify();
      try {
        await prompt.prompt();
        return (await prompt.userChoice).outcome;
      } catch {
        return "panel_install_failed";
      }
    },
  };
}

export function isAppleMobile(nav: Navigator) {
  return /iPhone|iPad|iPod/.test(nav.userAgent) || (nav.platform === "MacIntel" && nav.maxTouchPoints > 1);
}
