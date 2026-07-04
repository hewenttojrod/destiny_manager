/**
 * StatSummaryCard component.
 * Renders a single stat summary tile with value and tier.
 */

type StatSummaryCardProps = {
  name: string;
  value: number;
  tier?: number;
};

export default function StatSummaryCard({
  name,
  value,
  tier,
}: StatSummaryCardProps) {
  return (
    <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
      <div className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
        {name}
      </div>
      <div className="mt-1 text-xl font-mono font-bold">{value}</div>
      {tier !== undefined && tier > 0 && (
        <div className="text-xs text-slate-500">Tier {tier}</div>
      )}
    </div>
  );
}
