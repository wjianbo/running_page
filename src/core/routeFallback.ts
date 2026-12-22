import { isValidPolyline } from './polyline';

type MappedActivity = { summary_polyline?: string | null };

export const hasRoute = (activity: MappedActivity): boolean => {
  return isValidPolyline(activity.summary_polyline);
};

/** Never substitute an unrelated route for a selected activity. */
export function routeForActivity<T extends MappedActivity>(
  selected: T
): T | null {
  return hasRoute(selected) ? selected : null;
}
