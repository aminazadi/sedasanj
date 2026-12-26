import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Skeleton, SkeletonRegion } from '@cbi/web-shared/components/Skeleton';
import { fmt, query, request } from '../../api';
import type { ContactPage } from '../../types';

const PAGE_SIZE = 10;
export default function VoiceContacts({ onSelect }: { onSelect: (number: string) => void }) {
  const [params, setParams] = useSearchParams();
  const search = params.get('voice_contact_q') ?? '';
  const value = Number(params.get('voice_contact_offset') ?? 0);
  const offset = Number.isSafeInteger(value) && value >= 0 ? value : 0;
  const [debounced, setDebounced] = useState(search);
  const [data, setData] = useState<ContactPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  function update(values: Record<string, string>) {
    const next = new URLSearchParams(params);
    for (const [key, entry] of Object.entries(values)) {
      if (entry) next.set(key, entry); else next.delete(key);
    }
    setParams(next, { replace: true });
  }
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(search.trim()), 300);
    return () => window.clearTimeout(timer);
  }, [search]);
  useEffect(() => {
    if (search.trim() !== debounced) return;
    const controller = new AbortController();
    setLoading(true);
    setError(false);
    request<ContactPage>(`/v1/contacts${query({ q: debounced, offset, limit: PAGE_SIZE })}`, { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setData(result); })
      .catch(() => { if (!controller.signal.aborted) setError(true); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [debounced, offset, retry, search]);
  return <div className="space-y-3" role="tabpanel" id="voice-contacts-panel" aria-labelledby="voice-contacts-tab">
    <label className="block"><span className="sr-only">جست‌وجو در مخاطبین</span><input className="input w-full" type="search" maxLength={200} value={search} placeholder="نام، شماره، شرکت، ایمیل، استان یا شهر" onChange={event => update({ voice_contact_q: fmt.latinDigits(event.target.value), voice_contact_offset: '' })} /></label>
    {error ? <div role="alert" className="text-xs text-[var(--color-danger)]">دریافت مخاطبان انجام نشد. اتصال را بررسی کنید و دوباره تلاش کنید. <bdi dir="ltr">VOICE-CONTACTS-0001</bdi> <button type="button" className="underline" onClick={() => setRetry(old => old + 1)}>تلاش دوباره</button></div>
      : loading || search.trim() !== debounced ? <SkeletonRegion label="در حال دریافت مخاطبان"><div className="divide-y divide-ink/10">{Array.from({ length: PAGE_SIZE }, (_, index) => <div key={index} className="flex items-center justify-between gap-2 px-1 py-3"><Skeleton className="h-4 w-24" /><Skeleton className="h-4 w-20" /></div>)}</div></SkeletonRegion>
      : data?.items.length ? <ul className="divide-y divide-ink/10">{data.items.map(contact => <li key={contact.id}><button type="button" onClick={() => onSelect(contact.phone_number)} className="flex w-full items-center justify-between gap-2 px-1 py-3 text-right hover:bg-ink/5" aria-label={`انتخاب ${contact.name}، ${contact.phone_number}`}><span className="min-w-0 flex-1"><span title={contact.name} className="block truncate text-sm font-medium">{contact.name}</span>{contact.company && <span title={contact.company} className="block truncate text-xs text-ink-soft">{contact.company}</span>}</span><bdi dir="ltr" className="shrink-0 text-sm text-ink-soft">{fmt.digits(contact.phone_number)}</bdi></button></li>)}</ul> : <p className="py-4 text-center text-sm text-ink-soft">{search ? 'مخاطبی با این جست‌وجو پیدا نشد.' : 'دفترچه تلفن خالی است.'}</p>}
    {data && !error && <div className="flex items-center justify-between gap-2 text-xs"><button type="button" disabled={offset === 0 || loading} onClick={() => update({ voice_contact_offset: offset > PAGE_SIZE ? String(offset - PAGE_SIZE) : '' })} className="btn-ghost disabled:opacity-40">قبلی</button><span>صفحه {fmt.int(Math.floor(offset / PAGE_SIZE) + 1)} از {fmt.int(data.pages)}</span><button type="button" disabled={offset + PAGE_SIZE >= data.total || loading} onClick={() => update({ voice_contact_offset: String(offset + PAGE_SIZE) })} className="btn-ghost disabled:opacity-40">بعدی</button></div>}
  </div>;
}
