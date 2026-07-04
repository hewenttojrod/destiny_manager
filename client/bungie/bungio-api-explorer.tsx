/**
 * BungIO API Explorer.
 * Lets end users select a BungIO endpoint, configure parameters,
 * execute the call, and inspect the raw JSON response with timing metadata.
 */
import { useState } from "react";

import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

import JsonViewer from "../core/json-viewer";
import { CLASSES } from "../shared/constants";

// ---------------------------------------------------------------------------
// Endpoint definitions — mirrors the BungIO Ninja router
// ---------------------------------------------------------------------------
type EndpointDef = {
  label: string;
  method: string;
  path: string;
  params: { name: string; type: string; placeholder: string; required: boolean }[];
};

const ENDPOINTS: EndpointDef[] = [
  {
    label: "Manifest Info",
    method: "GET",
    path: "/bungio/manifest-info",
    params: [],
  },
  {
    label: "Item Detail",
    method: "GET",
    path: "/bungio/item/{item_hash}",
    params: [
      {
        name: "item_hash",
        type: "number",
        placeholder: "e.g. 100",
        required: true,
      },
    ],
  },
];

type ExplorerResult = {
  status: number;
  endpoint: string;
  timing_ms: number;
  source: string;
  data: Record<string, unknown> | null;
};

// ---------------------------------------------------------------------------
// Main component
// ---------------------------------------------------------------------------
export default function BungioApiExplorer() {
  const [selectedEndpoint, setSelectedEndpoint] = useState(ENDPOINTS[0]);
  const [params, setParams] = useState<Record<string, string>>({});
  const [result, setResult] = useState<ExplorerResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Reset params when endpoint changes
  const handleEndpointChange = (index: number) => {
    setSelectedEndpoint(ENDPOINTS[index]);
    setParams({});
    setResult(null);
    setError(null);
  };

  const handleParamChange = (name: string, value: string) => {
    setParams((prev) => ({ ...prev, [name]: value }));
  };

  const handleExecute = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    // Build the URL with params interpolated
    let url = selectedEndpoint.path;
    for (const [key, value] of Object.entries(params)) {
      url = url.replace(`{${key}}`, encodeURIComponent(value));
    }

    try {
      const response = await fetch(`/api/destiny_manager${url}`);
      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <FormBody title="BungIO API Explorer" subtitle="Explore BungIO endpoints and inspect raw JSON responses.">
      {/* Endpoint selector */}
      <SectionPanel title="Endpoint">
        <div className="mb-4">
          <label className="mb-1 block text-sm font-medium">
            Select Endpoint
          </label>
          <select
            className={CLASSES.inputLg}
            onChange={(e) => handleEndpointChange(Number(e.target.value))}
          >
            {ENDPOINTS.map((ep, i) => (
              <option key={ep.path} value={i}>
                {ep.label} ({ep.method} {ep.path})
              </option>
            ))}
          </select>
        </div>

        {/* Dynamic param inputs */}
        {selectedEndpoint.params.map((param) => (
          <div key={param.name} className="mb-3">
            <label className="mb-1 block text-sm font-medium">
              {param.name} {param.required && <span className="text-red-500">*</span>}
            </label>
            <input
              className={CLASSES.inputLg}
              type={param.type}
              placeholder={param.placeholder}
              value={params[param.name] || ""}
              onChange={(e) => handleParamChange(param.name, e.target.value)}
            />
          </div>
        ))}

        {error && <p className={CLASSES.errorBanner}>{error}</p>}

        <button
          className={CLASSES.btnPrimary}
          onClick={handleExecute}
          disabled={loading}
        >
          {loading ? "Executing…" : "Execute"}
        </button>
      </SectionPanel>

      {/* Response viewer */}
      {result && (
        <SectionPanel title="Response">
          <div className="mb-2 flex gap-4 text-sm text-gray-500 dark:text-gray-400">
            <span>Status: {result.status}</span>
            <span>Time: {result.timing_ms}ms</span>
            <span>Source: {result.source}</span>
          </div>
          <JsonViewer data={result.data} />
        </SectionPanel>
      )}
    </FormBody>
  );
}
