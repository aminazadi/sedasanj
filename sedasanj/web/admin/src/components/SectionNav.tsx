import { Link, useSearchParams } from "react-router-dom";

type Section = readonly [id: string, label: string];

export function useSection(sections: readonly Section[]) {
  const [params] = useSearchParams();
  return sections.find(([id]) => id === params.get("tab"))?.[0] ?? sections[0][0];
}

export function SectionNav({ sections, active }: { sections: readonly Section[]; active: string }) {
  const [params] = useSearchParams();
  return (
    <nav className="flex flex-wrap gap-2 border-b border-slate-200 pb-2" aria-label="بخش‌های صفحه">
      {sections.map(([id, label]) => {
        const query = new URLSearchParams(params);
        query.set("tab", id);
        return <Link key={id} to={{ search: query.toString() }} aria-current={active === id ? "page" : undefined}
          className={active === id ? "btn rounded-none" : "btn-ghost rounded-none"}>{label}</Link>;
      })}
    </nav>
  );
}
