import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "@cbi/web-shared/lib/theme";
import App from "./App";
import { ToastProvider } from "./components/Toast";
import { AuthProvider } from "./auth";
import { installResponsiveTables } from "@cbi/web-shared/lib/responsiveTables";
import "./index.css";
import "@cbi/web-shared/styles/skeleton.css";
import "@cbi/web-shared/styles/mobile.css";

// On phones data tables render as labelled cards, including rows rendered later.
installResponsiveTables();

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <ToastProvider>
            <App />
          </ToastProvider>
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  </React.StrictMode>,
);
