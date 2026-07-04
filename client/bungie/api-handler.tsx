/**
* Bungie API Handler.
* Build and execute Bungie API calls with component selection.
*/
import { useEffect, useState } from "react";

import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

import JsonViewer from "../core/json-viewer";
import type { BungieComponentDefinition } from "../../shared/types";
import { ENDPOINTS, CLASSES } from "../shared/constants";

type BungieResult = {
status_code: number;
url: string;
response: Record<string, unknown>;
};

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------
function ApiInputs({
apiEndpoint,
method,
selectedComponents,
componentChoices,
componentsError,
error,
loading,
onEndpointChange,
onMethodChange,
onToggleComponent,
onExecute,
}: {
apiEndpoint: string;
method: string;
selectedComponents: number[];
componentChoices: BungieComponentDefinition[];
componentsError: string | null;
error: string | null;
loading: boolean;
onEndpointChange: (v: string) => void;
onMethodChange: (v: string) => void;
onToggleComponent: (value: number, checked: boolean) => void;
onExecute: () => void;
}) {
return (
<SectionPanel title="Inputs">
<div className="mb-3">
<label className="mb-1 block text-sm font-medium">Endpoint</label>
<input
className={CLASSES.inputLg}
value={apiEndpoint}
onChange={(e) => onEndpointChange(e.target.value)}
/>
</div>

<div className="mb-3">
<label className="mb-1 block text-sm font-medium">Method</label>
<select
className={CLASSES.inputLg}
value={method}
onChange={(e) => onMethodChange(e.target.value)}
>
<option value="GET">GET</option>
<option value="POST">POST</option>
</select>
</div>

<div className="mb-4">
<p className="mb-1 text-sm font-medium">Components</p>
{componentsError ? (
<p className="text-sm text-red-600 dark:text-red-400">{componentsError}</p>
) : (
<div className="max-h-64 space-y-1 overflow-y-auto pr-1">
{componentChoices.map((c) => (
<label key={c.value} className="flex items-center gap-2 text-sm">
<input
type="checkbox"
checked={selectedComponents.includes(c.value)}
onChange={(e) => onToggleComponent(c.value, e.target.checked)}
/>
{c.label} ({c.value})
</label>
))}
</div>
)}
</div>

{error && <p className={CLASSES.errorBanner}>{error}</p>}

<button
className={CLASSES.btnPrimary}
onClick={onExecute}
disabled={loading}
>
{loading ? "Calling…" : "Execute"}
</button>
</SectionPanel>
);
}

function ApiResponsePanel({ result }: { result: BungieResult | null }) {
return (
<SectionPanel title="Response">
{result ? (
<>
<p className="mb-2 text-xs text-slate-500">
HTTP {result.status_code} · {result.url}
</p>
<JsonViewer data={result.response} />
</>
) : (
<p className="text-sm text-slate-500">Execute a call to see results.</p>
)}
</SectionPanel>
);
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function ApiHandler() {
const [apiEndpoint, setApiEndpoint] = useState("Destiny2/3/Profile/4611686018536750275/");
const [method, setMethod] = useState("GET");
const [selectedComponents, setSelectedComponents] = useState<number[]>([200]);
const [componentChoices, setComponentChoices] = useState<BungieComponentDefinition[]>([]);
const [componentsError, setComponentsError] = useState<string | null>(null);
const [result, setResult] = useState<BungieResult | null>(null);
const [loading, setLoading] = useState(false);
const [error, setError] = useState<string | null>(null);

useEffect(() => {
let cancelled = false;

fetch(ENDPOINTS.BUNGIE_COMPONENTS)
.then((res) => {
if (!res.ok) {
throw new Error(`Failed to load components (HTTP ${res.status})`);
}
return res.json() as Promise<BungieComponentDefinition[]>;
})
.then((choices) => {
if (cancelled) return;

setComponentChoices(choices);
setSelectedComponents((prev) => {
if (prev.length > 0) return prev;
const characterComponent = choices.find((c) => c.value === 200);
return characterComponent ? [characterComponent.value] : [];
});
})
.catch((e: unknown) => {
if (!cancelled) setComponentsError(String(e));
});

return () => {
cancelled = true;
};
}, []);

const toggleComponent = (value: number, checked: boolean) => {
setSelectedComponents((prev) =>
checked
? prev.includes(value)
? prev
: [...prev, value]
: prev.filter((v) => v !== value)
);
};

const handleCall = async () => {
setLoading(true);
setError(null);
try {
const res = await fetch(ENDPOINTS.BUNGIE_CALL, {
method: "POST",
headers: { "Content-Type": "application/json" },
credentials: "include",
body: JSON.stringify({
endpoint: apiEndpoint,
method,
components: selectedComponents,
}),
});
const data = (await res.json()) as BungieResult | { detail: string };
if ("detail" in data) {
setError(data.detail);
} else {
setResult(data as BungieResult);
}
} catch (e: unknown) {
setError(String(e));
} finally {
setLoading(false);
}
};

return (
<FormBody
title="API Handler"
subtitle="Build and execute Bungie API calls."
>
<div className="grid grid-cols-1 gap-4 md:grid-cols-2">
<ApiInputs
apiEndpoint={apiEndpoint}
method={method}
selectedComponents={selectedComponents}
componentChoices={componentChoices}
componentsError={componentsError}
error={error}
loading={loading}
onEndpointChange={setApiEndpoint}
onMethodChange={setMethod}
onToggleComponent={toggleComponent}
onExecute={handleCall}
/>

<ApiResponsePanel result={result} />
</div>
</FormBody>
);
}
