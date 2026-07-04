/**
 * JsonPanel component.
 * Renders a collapsible JSON viewer panel with a title header.
 */
import JsonViewer from "../../core/json-viewer";

type JsonPanelProps = {
  title: string;
  data: unknown;
  maxDepth?: number;
};

export default function JsonPanel({ title, data, maxDepth }: JsonPanelProps) {
  return (
    <div className="rounded-lg border border-slate-200 dark:border-slate-700">
      <div className="border-b border-slate-100 px-3 py-2 dark:border-slate-800">
        <h5 className="text-sm font-semibold text-slate-800 dark:text-slate-200">
          {title}
        </h5>
      </div>
      <div className="max-h-96 overflow-auto p-3">
        <JsonViewer data={data} maxDepth={maxDepth} />
      </div>
    </div>
  );
}
