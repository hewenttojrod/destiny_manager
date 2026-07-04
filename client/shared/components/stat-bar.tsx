/**
 * StatBar component.
 * Renders a single stat with a progress bar visualization.
 */

type StatBarProps = {
  name: string;
  value: number;
  maxValue?: number;
};

export default function StatBar({ name, value, maxValue = 100 }: StatBarProps) {
  const pct = Math.min(100, Math.max(0, (value / maxValue) * 100));

  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-sm">
        <span className="font-medium text-slate-700 dark:text-slate-300">{name}</span>
        <span className="font-mono text-slate-500 dark:text-slate-400">{value}</span>
      </div>
      <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-700">
        <div
          className="h-2 rounded-full bg-blue-500 dark:bg-blue-400"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
