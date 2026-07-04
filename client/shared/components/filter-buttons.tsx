/**
 * FilterButtons component.
 * Renders a group of toggle buttons for filtering (e.g., class filter).
 */

type FilterButtonsProps = {
  options: { label: string; value: number | string }[];
  activeValues: Set<number | string>;
  onToggle: (value: number | string) => void;
  onClear?: () => void;
};

export default function FilterButtons({
  options,
  activeValues,
  onToggle,
  onClear,
}: FilterButtonsProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {options.map((option) => (
        <button
          key={String(option.value)}
          onClick={() => onToggle(option.value)}
          className={[
            "rounded px-3 py-1.5 text-sm font-medium transition-colors",
            activeValues.has(option.value)
              ? "bg-blue-600 text-white"
              : "bg-slate-200 text-slate-700 hover:bg-slate-300 dark:bg-slate-700 dark:text-slate-200 dark:hover:bg-slate-600",
          ].join(" ")}
        >
          {option.label}
        </button>
      ))}
      {activeValues.size > 0 && onClear && (
        <button
          onClick={onClear}
          className="rounded px-3 py-1.5 text-sm text-slate-500 underline hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200"
        >
          Clear
        </button>
      )}
    </div>
  );
}
