/**
 * InfoGrid component.
 * Renders key-value pairs in a two-column grid layout.
 */

type InfoGridProps = {
  items: { label: string; value: React.ReactNode }[];
};

export default function InfoGrid({ items }: InfoGridProps) {
  return (
    <div className="grid grid-cols-2 gap-x-6 gap-y-2">
      {items.map(({ label, value }) => (
        <div key={label}>
          <div className="text-sm text-slate-500 dark:text-slate-400">{label}</div>
          <div className="text-sm">{value}</div>
        </div>
      ))}
    </div>
  );
}
