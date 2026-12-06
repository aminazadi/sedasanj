import { NavLink } from "react-router-dom";

export function MessengerNav() {
  return (
    <nav className="flex flex-wrap gap-2 border-b border-slate-200 pb-2" aria-label="تنظیمات پیام‌رسان‌ها">
      <NavLink className={({ isActive }) => isActive ? "btn rounded-none" : "btn-ghost rounded-none"}
        to="/messenger-default-bots">ربات‌های پیش‌فرض</NavLink>
      <NavLink className={({ isActive }) => isActive ? "btn rounded-none" : "btn-ghost rounded-none"}
        to="/messenger-settings">پروکسی و اتصال</NavLink>
    </nav>
  );
}
