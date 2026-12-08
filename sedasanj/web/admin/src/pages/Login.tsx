import SocialAuth from "@cbi/web-shared/components/SocialAuth";
import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useToast } from "../components/Toast";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { isCompleteOtp, normalizeOtp } from "@cbi/web-shared/lib/otp";
import { ApiError, fmt, request } from "../api";
import { useAuth } from "../auth";
import logo from "../assets/logo-small-fa.webp";

export default function Login() {
  const { login, acceptSession } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const notify = useToast();
  const [busy, setBusy] = useState(false);
  const [totp, setTotp] = useState("");
  const [step, setStep] = useState<"password" | "totp">("password");
  const autoSubmittedOtp = useRef("");

  async function authenticate() {
    if (busy) return;
    setBusy(true);
    try {
      if (step === "password") {
        const result = await request<{ requires_totp: boolean }>("/v1/admin/auth/check", {
          method: "POST", body: { email, password }, retry: false,
        });
        if (result.requires_totp) {
          setStep("totp");
          return;
        }
      }
      await login(email, password, totp);
      notify("وارد پنل مدیریت شدید.");
      navigate("/");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "ورود ناموفق بود. اتصال را بررسی کنید و دوباره تلاش کنید.", "error");
    } finally {
      setBusy(false);
    }
  }
  function submit(event: React.FormEvent) {
    event.preventDefault();
    void authenticate();
  }
  useEffect(() => {
    if (step !== "totp" || !isCompleteOtp(totp)) {
      autoSubmittedOtp.current = "";
      return;
    }
    if (busy || autoSubmittedOtp.current === totp) return;
    autoSubmittedOtp.current = totp;
    void authenticate();
  }, [busy, step, totp]);

  return (
    <main
      className="relative flex min-h-screen items-center justify-center overflow-hidden bg-slate-50 px-4 py-8"
      style={{ backgroundImage: "radial-gradient(circle, rgb(var(--color-primary-rgb) / calc(0.18 * var(--pattern-opacity))) 0 1px, transparent 1.15px)", backgroundPosition: "0 0", backgroundSize: "8px 8px" }}
    >
      <div className="relative w-full max-w-md">
        <div className="mb-5 flex w-full justify-center">
          <img className="block h-14 w-auto sm:h-16" src={logo} alt="صدا سنج" />
        </div>
        <form
          onSubmit={submit}
          className="relative w-full overflow-hidden border border-brand-200 bg-canvas/90 p-6 shadow-2xl shadow-brand-950/10 backdrop-blur-sm sm:p-8"
        >
        <div className="mb-6 border-r-4 border-brand-500 pr-3">
          <h1 className="text-2xl font-bold text-slate-900">ورود به پنل مدیریت</h1>
        </div>
        {step === "password" ? <><label className="label font-medium text-slate-700" htmlFor="email">
          ایمیل
        </label>
        <input
          id="email"
          className="input mb-4 border-slate-200 bg-slate-50 py-2.5 focus:bg-canvas"
          type="text"
          autoComplete="username"
          dir="ltr"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          required
        />
        <label className="label font-medium text-slate-700" htmlFor="password">
          گذرواژه
        </label>
        <PasswordInput
          id="password"
          containerClassName="mb-4" className="input border-slate-200 bg-slate-50 py-2.5 focus:bg-canvas"
          dir="ltr"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          required
        />
        </> : <>
        <label className="label font-medium text-slate-700" htmlFor="totp">کد گوگل آتنتیکیتور</label>
        <input
          id="totp"
          className="input mb-4 border-slate-200 bg-slate-50 py-2.5 focus:bg-canvas"
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          pattern="[0-9]{6}"
          dir="ltr"
          value={fmt.digits(totp)}
          onChange={(event) => setTotp(normalizeOtp(event.target.value))}
          autoFocus
          required
        />
        <button type="button" className="mb-4 text-sm text-brand-600" onClick={() => { setStep("password"); setTotp(""); }}>بازگشت و ویرایش ایمیل یا گذرواژه</button>
        </>}
        <button className="btn w-full py-3 font-bold shadow-lg shadow-brand-500/25" disabled={busy}>
          {busy ? "…" : step === "totp" ? "تأیید و ورود" : "ادامه"}
        </button>
        </form>
        {step === "password" && <SocialAuth request={request} surface="staff" onSession={(pair) => {
          acceptSession(pair);
          navigate("/");
        }} />}
      </div>
    </main>
  );
}
