import SiteScripts from "./components/SiteScripts";
import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "@cbi/web-shared/lib/theme";
import { ToastProvider } from "@cbi/web-shared/components/Toast";
import App from "./App";
import { VoiceProvider } from "./components/voice/VoiceCallButton";
import SharedScheduledReport from "./pages/SharedScheduledReport";
import { AuthProvider } from "./auth";
import RouteSeo from "./seo/RouteSeo";
import { installResponsiveTables } from "@cbi/web-shared/lib/responsiveTables";
import "./index.css";
import "@cbi/web-shared/styles/skeleton.css";
import "@cbi/web-shared/styles/mobile.css";

// A shared report has its own document entry so configured site scripts cannot read it.
const sharedReport = window.location.pathname === "/report";

// On phones data tables render as labelled cards, including rows rendered later.
installResponsiveTables();

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider>
      <BrowserRouter>
        {sharedReport ? <AuthProvider><SharedScheduledReport /></AuthProvider> : <AuthProvider>
          <RouteSeo />
          <SiteScripts />
          <ToastProvider>
            <VoiceProvider><App /></VoiceProvider>
          </ToastProvider>
        </AuthProvider>}
      </BrowserRouter>
    </ThemeProvider>
  </React.StrictMode>,
);
