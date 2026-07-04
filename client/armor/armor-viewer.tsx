/**
 * Armor viewer page.
 * Look up Destiny 2 armor items from the manifest by hash ID.
 * Displays name, stats, and raw JSON in a tabbed panel.
 */
import { useState } from "react";

import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

import JsonViewer from "../core/json-viewer";
import TabBar from "../shared/components/tab-bar";
import BungieImage from "../shared/components/bungie-image";
import ErrorBanner from "../shared/components/error-banner";
import { ENDPOINTS, CLASSES } from "../shared/constants";

type ViewerResult = {
  hash_id: number;
  table: string;
  name: string;
  thumbnail: string;
  description?: string;
  data?: Record<string, unknown>;
  stats?: Record<string, number>;
};

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------
function LookupForm({
  hashId,
  onHashIdChange,
  loading,
  onLookup,
}: {
  hashId: string;
  onHashIdChange: (v: string) => void;
  loading: boolean;
  onLookup: () => void;
}) {
  return (
    <div className="mb-4 flex gap-3">
      <input
        type="text"
        value={hashId}
        onChange={(e) => onHashIdChange(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && onLookup()}
        placeholder="Armor Hash ID (e.g. 2628525543)"
        className={`flex-1 ${CLASSES.input}`}
      />
      <button
        className={CLASSES.btnPrimary}
        onClick={onLookup}
        disabled={loading}
      >
        {loading ? "Loading…" : "Look Up"}
      </button>
    </div>
  );
}

function StatsTable({ stats }: { stats: Record<string, number> }) {
  return (
    <table className="w-full text-sm">
      <tbody>
        {Object.entries(stats).map(([k, v]) => (
          <tr key={k} className="border-b border-slate-100 dark:border-slate-800">
            <td className="py-1 pr-4 font-medium">{k}</td>
            <td className="py-1">{v}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function DetailsTab({ result }: { result: ViewerResult }) {
  return (
    <div>
      {result.description && (
        <p className="mb-3 text-sm">{result.description}</p>
      )}
      {result.stats && Object.keys(result.stats).length > 0 ? (
        <StatsTable stats={result.stats} />
      ) : (
        <p className="text-sm text-slate-500">No stat data available.</p>
      )}
    </div>
  );
}

function ArmorResultPanel({ result }: { result: ViewerResult }) {
  const [activeTab, setActiveTab] = useState<"details" | "raw">("details");

  return (
    <SectionPanel>
      <div className="mb-3 flex items-center gap-3">
        {result.thumbnail && (
          <BungieImage path={result.thumbnail} className="h-12 w-12 object-contain" />
        )}
        <div>
          <h3 className="text-base font-semibold">{result.name}</h3>
          <p className="text-xs text-slate-500">
            {result.table} · hash {result.hash_id}
          </p>
        </div>
      </div>

      <TabBar
        tabs={["details", "raw"]}
        activeTab={activeTab}
        onChange={setActiveTab}
      />

      {activeTab === "details" && <DetailsTab result={result} />}
      {activeTab === "raw" && <JsonViewer data={result.data ?? result} />}
    </SectionPanel>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function ArmorViewer() {
  const [hashId, setHashId] = useState("2628525543");
  const [result, setResult] = useState<ViewerResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleLookup = async () => {
    if (!hashId.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${ENDPOINTS.ARMOR_VIEWER}?hash_id=${encodeURIComponent(hashId)}`);
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError((body as { detail?: string }).detail ?? `HTTP ${res.status}`);
        setResult(null);
      } else {
        setResult(await res.json());
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <FormBody
      title="Armor Viewer"
      subtitle="Look up Destiny 2 armor from the manifest by hash ID."
    >
      <LookupForm
        hashId={hashId}
        onHashIdChange={setHashId}
        loading={loading}
        onLookup={handleLookup}
      />

      {error && <ErrorBanner message={error} />}

      {result && <ArmorResultPanel result={result} />}
    </FormBody>
  );
}
