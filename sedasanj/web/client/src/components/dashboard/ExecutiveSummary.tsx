import { Icon } from "@iconify/react";
import arrowDownRightIcon from "@iconify-icons/lucide/arrow-down-right";
import arrowUpRightIcon from "@iconify-icons/lucide/arrow-up-right";
import chevronLeftIcon from "@iconify-icons/lucide/chevron-left";
import flagIcon from "@iconify-icons/lucide/flag";
import { Link, parsePath, useSearchParams } from "react-router-dom";
import { fmt } from "../../api";
import { useAuth } from "../../auth";
import { canVisitPanel } from "../../lib/panelAccess";
import type { KpiDashboard } from "../../types";
import { attentionLabel, attentionRowId, singleAttentionDestination } from "./AttentionPanel";
import { groupActions, relativeChange, summarize, type ActionGroup } from "./dashboardInsights.mjs";
import { DeltaBadge } from "./KpiTiles";

function PriorityAction({ group, showActions, range }: {
  group: ActionGroup;
  showActions: boolean;
  range: { from: string; to: string };
}) {
  const { session } = useAuth();
  const [searchParams] = useSearchParams();
  const label = attentionLabel(group.type);
  const destination = singleAttentionDestination(group, range);
  const path = destination ? parsePath(destination) : null;
  const params = new URLSearchParams(searchParams);
  params.set("attention", group.type);
  const to = path?.pathname && canVisitPanel(session, path.pathname, path.search)
    ? destination
    : !destination && showActions
      ? { search: `?${params}`, hash: `#${attentionRowId(group.type)}` }
      : null;

  return <div className="exec-summary__attention">
    <span className="exec-summary__attention-copy">
      <Icon icon={flagIcon} aria-hidden="true" />
      <span>{label} <strong>({fmt.int(group.count)} مورد)</strong></span>
    </span>
    {to ? <Link to={to} className="exec-summary__action" aria-label={`بررسی ${label}`}>
      بررسی مورد{group.count > 1 ? "ها" : ""}
      <Icon icon={chevronLeftIcon} aria-hidden="true" />
    </Link> : null}
  </div>;
}

export function ExecutiveSummary({ data, operator, showActions }: {
  data: KpiDashboard;
  operator: boolean;
  showActions: boolean;
}) {
  const c = data.cards;
  const summary = summarize(c, { operator });
  const priority = groupActions(data.actions)[0];
  const rateText = (value: number | null) => value == null ? null : `${fmt.decimal(value)}٪`;
  const metrics = [
    { label: operator ? "فروش من" : "فروش", value: fmt.int(c.explicit_wins), change: relativeChange(c.explicit_wins, c.previous_explicit_wins), unit: "percent" },
    { label: operator ? "نرخ تبدیل من" : "نرخ تبدیل", value: rateText(c.ai_win_rate.value), change: c.ai_win_rate.change ?? null, unit: "points" },
    { label: "رضایت مشتری", value: rateText(c.satisfaction_rate.value), change: c.satisfaction_rate.change ?? null, unit: "points" },
  ] as const;

  return <section className="exec-summary" aria-labelledby="dashboard-summary-title">
    <div className="exec-summary__body">
      <div className="exec-summary__insights">
        <h2 id="dashboard-summary-title">خلاصه عملکرد</h2>
        <div aria-live="polite">
          {summary.message ? <p>{summary.message}</p> : <ul>
            {summary.highlights.map((highlight) => <li key={highlight.key}>
              <Icon className={`exec-summary__direction is-${highlight.direction}`} icon={highlight.direction === "up" ? arrowUpRightIcon : arrowDownRightIcon} aria-hidden="true" />
              <span>{highlight.text}</span>
            </li>)}
          </ul>}
        </div>
      </div>
      {!summary.empty ? <dl className="exec-summary__metrics">
        {metrics.map((metric) => <div key={metric.label}>
          <dt>{metric.label}</dt>
          <dd className="exec-summary__metric-value">
            {metric.value == null ? <><span aria-hidden="true">—</span><span className="sr-only">داده‌ای ثبت نشده</span></> : metric.value}
          </dd>
          <dd className="exec-summary__metric-change">
            {metric.value == null ? <span className="exec-summary__missing" aria-hidden="true">داده‌ای ثبت نشده</span>
              : <DeltaBadge change={metric.change} unit={metric.unit} />}
          </dd>
        </div>)}
      </dl> : null}
    </div>
    {priority ? <PriorityAction group={priority} showActions={showActions} range={{ from: data.from_date, to: data.to_date }} /> : null}
  </section>;
}
