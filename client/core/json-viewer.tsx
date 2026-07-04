/**
 * Collapsible JSON tree viewer.
 * Renders arbitrary JSON data as an expandable/collapsible tree.
 */
import { useState } from "react";

type JsonNodeProps = {
  label?: string | number | null;
  value: unknown;
  depth?: number;
  maxDepth?: number;
};

export default function JsonViewer({ data, maxDepth }: { data: unknown; maxDepth?: number }) {
  return (
    <div className="font-mono text-xs overflow-auto">
      <JsonNode value={data} depth={0} maxDepth={maxDepth} />
    </div>
  );
}

function JsonNode({ label, value, depth = 0, maxDepth }: JsonNodeProps) {
  const [collapsed, setCollapsed] = useState(depth > 2);

  const isArray = Array.isArray(value);
  const isObject = value !== null && typeof value === "object" && !isArray;

  if (isArray || isObject) {
    const entries = isArray
      ? (value as unknown[]).map((v, i) => [i, v] as [string | number, unknown])
      : Object.entries(value as Record<string, unknown>);
    const openBracket = isArray ? "[" : "{";
    const closeBracket = isArray ? "]" : "}";
    const summary = isArray
      ? `Array(${(value as unknown[]).length})`
      : `{${entries.length > 0 ? "…" : ""}}`;

    // Hit max depth - show collapsed summary only
    if (maxDepth !== undefined && depth >= maxDepth) {
      return (
        <div>
          {label !== null && label !== undefined && (
            <span className="text-blue-600 dark:text-blue-400">{label}: </span>
          )}
          <span className="text-slate-500">{summary}</span>
        </div>
      );
    }

    return (
      <div>
        <span>
          {label !== null && label !== undefined && (
            <span className="text-blue-600 dark:text-blue-400">{label}: </span>
          )}
          <button
            className="text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 select-none"
            onClick={() => setCollapsed((c) => !c)}
          >
            {collapsed ? `▶ ${summary}` : `▼ ${openBracket}`}
          </button>
        </span>
        {!collapsed && (
          <>
            <div className="ml-4 border-l border-slate-200 dark:border-slate-700 pl-2">
              {entries.map(([k, v]) => (
                <JsonNode key={String(k)} label={k} value={v} depth={depth + 1} maxDepth={maxDepth} />
              ))}
            </div>
            <span className="text-slate-500">{closeBracket}</span>
          </>
        )}
      </div>
    );
  }

  const colorClass =
    typeof value === "string"
      ? "text-green-700 dark:text-green-400"
      : typeof value === "number"
        ? "text-orange-600 dark:text-orange-400"
        : typeof value === "boolean"
          ? "text-purple-600 dark:text-purple-400"
          : "text-slate-400";

  const display =
    typeof value === "string" ? `"${value}"` : String(value);

  return (
    <div>
      {label !== null && label !== undefined && (
        <span className="text-blue-600 dark:text-blue-400">{label}: </span>
      )}
      <span className={colorClass}>{display}</span>
    </div>
  );
}
