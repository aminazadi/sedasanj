import { phoneKey } from "./contactImport.mjs";

export function callContactNumber(call) {
  if (call.direction === "internal" || call.voicemail_context === "quick_demo") return null;
  const outbound = call.direction === "outbound";
  const name = outbound ? call.dialed_name : call.caller_name;
  const number = outbound ? call.dialed_number : call.caller_number;
  return name || !number ? null : phoneKey(number);
}
