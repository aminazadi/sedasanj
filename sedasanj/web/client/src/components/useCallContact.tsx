import { useState } from "react";
import { Icon } from "@iconify/react";
import userPlusIcon from "@iconify-icons/lucide/user-plus";
import { fmt } from "../api";
import { useAuth } from "../auth";
import { callContactNumber } from "../lib/callContact.mjs";
import type { CallSummary, Contact } from "../types";
import ContactDialog, { canCreateContact } from "./ContactDialog";

export function useCallContact(onSaved: (contact: Contact) => void) {
  const { session } = useAuth();
  const [number, setNumber] = useState<string | null>(null);
  const allowed = canCreateContact(session);

  function button(call: CallSummary, className = "grid h-9 w-8 shrink-0 place-items-center text-ink-soft hover:text-[var(--color-primary)]") {
    const phone = allowed && callContactNumber(call);
    if (!phone) return null;
    const label = `افزودن ${fmt.digits(phone)} به دفترچه تلفن`;
    return (
      <button type="button" className={className} title={label} aria-label={label}
        aria-haspopup="dialog" onClick={() => setNumber(phone)}>
        <Icon icon={userPlusIcon} className="h-4 w-4" aria-hidden="true" />
      </button>
    );
  }

  const dialog = allowed && number ? (
    <ContactDialog number={number} onClose={() => setNumber(null)} onSaved={onSaved} />
  ) : null;
  return { button, dialog };
}
