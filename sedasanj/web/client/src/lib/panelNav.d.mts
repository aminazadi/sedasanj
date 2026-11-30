export function activeNavTarget(targets: readonly string[], pathname: string, search: string): string | null;
export function pageTitleFor(
  pathname: string,
  search: string,
  labels: Record<string, string>,
  overrides?: Record<string, string>,
): string;
