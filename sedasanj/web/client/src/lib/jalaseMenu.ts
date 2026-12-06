import { useEffect } from "react";
import { useResource, type Resource } from "@cbi/web-shared/lib/useResource";
import { request } from "../api";

export interface JalaseMenuEntry {
  code: string;
  /** The page heading of this category (for example, "Consultation minutes"). */
  title: string;
  /** The shorter sidebar label (for example, "Consultations"). */
  label: string;
  icon?: string;
  hidden?: boolean;
}

export interface JalaseMenu {
  items: JalaseMenuEntry[];
  hidden: string[];
  /** Every category in catalogue order with its hidden flag, so settings keep the position. */
  categories: JalaseMenuEntry[];
}

const EMPTY_MENU: JalaseMenu = { items: [], hidden: [], categories: [] };

/**
 * The Jalase-Negar categories this organization offers. One shared cache for the sidebar and the
 * meetings page: both need the same list (the sidebar to label its items, the page to name the
 * category it is showing), and the page is not inside the sidebar, so neither can hand it over.
 * The cache belongs to a tenant, so switching accounts in one tab cannot reuse another's names.
 */
let cached: { tenantId: string; menu: JalaseMenu } | null = null;
let pending: Promise<JalaseMenu> | null = null;

function load(tenantId: string): Promise<JalaseMenu> {
  if (cached?.tenantId === tenantId) return Promise.resolve(cached.menu);
  pending ??= request<JalaseMenu>("/v1/jalase/org-menu")
    .then((menu) => {
      cached = { tenantId, menu };
      return menu;
    })
    .finally(() => { pending = null; });
  return pending;
}

/** The `output_type` the location is showing, or "" for the general minutes list. */
export function outputTypeFromSearch(search: string): string {
  return new URLSearchParams(search).get("output_type") ?? "";
}

/** Thrown away when an admin changes which categories are shown; the next mount fetches again. */
export function invalidateJalaseMenu(): void {
  cached = null;
}

/**
 * `tenantId` is null when the session may not open the meetings section, so nothing is fetched.
 * A refresh fetches again — admin settings change menu labels — and updates the shared cache.
 */
export function useJalaseMenu(tenantId: string | null | undefined): Resource<JalaseMenu> {
  const resource = useResource<JalaseMenu>(
    () => (tenantId ? load(tenantId) : Promise.resolve(EMPTY_MENU)),
    [tenantId],
  );
  useEffect(() => {
    if (resource.data && tenantId) cached = { tenantId, menu: resource.data };
  }, [resource.data, tenantId]);
  return resource;
}
