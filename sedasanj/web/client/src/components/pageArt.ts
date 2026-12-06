import office from "../assets/manager-office-line-art.webp";

export { default as EMPTY_STATE_ART } from "../../../shared/assets/empty-states/records.svg";
export { default as ALL_CLEAR_ART } from "../../../shared/assets/empty-states/all-clear.svg";
export { default as TREND_EMPTY_ART } from "../../../shared/assets/empty-states/trend.svg";
export { default as GOAL_ART } from "../../../shared/assets/empty-states/goal.svg";
export { default as TEAM_ART } from "../../../shared/assets/empty-states/team.svg";

export type PageArt = { src: string; fit: "illustration" | "backdrop" };

const DASHBOARD_ART: PageArt = { src: office, fit: "backdrop" };

export function artForPath(_pathname: string): PageArt {
  return DASHBOARD_ART;
}
