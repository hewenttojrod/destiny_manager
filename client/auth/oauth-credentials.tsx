/**
* OAuth Credentials page.
* Allows the user to view, save, and clear Bungie API credentials.
* Credentials are persisted to a .env file (gitignored) via the auth API.
*/
import { useEffect, useState } from "react";

import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

import { ENDPOINTS, CLASSES } from "../shared/constants";

type Credentials = {
BUNGIE_API_KEY: string;
BUNGIE_CLIENT_ID: string;
BUNGIE_CLIENT_SECRET: string;
};

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------
function InstructionsPanel() {
return (
<SectionPanel title="How to get your credentials">
<ol className="list-decimal space-y-1 pl-5 text-sm">
<li>
Visit{" "}
<a
href="https://www.bungie.net/en/Application"
            target="_blank"
            rel="noreferrer"
            className="text-blue-600 underline dark:text-blue-400"
          >
bungie.net/en/Application
</a>{" "}
and create (or select) your application.
</li>
<li>Set the OAuth Client Type to <strong>Confidential</strong>.</li>
<li>
Set the Redirect URL to{" "}
<code className="rounded bg-slate-100 px-1 text-xs dark:bg-slate-800">
https://localhost/api/destiny_manager/auth/callback/
</code>
</li>
<li>
Copy the <strong>API Key</strong>, <strong>OAuth client_id</strong>, and <strong>OAuth client_secret</strong>.
</li>
<li>Paste them into the form below and click <strong>Save</strong>.</li>
</ol>
</SectionPanel>
);
}

function CredentialsForm() {
const [apiKey, setApiKey] = useState("");
  const [clientId, setClientId] = useState("");
  const [clientSecret, setClientSecret] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [hasCredentials, setHasCredentials] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(null);
    fetch(ENDPOINTS.AUTH_CREDENTIALS)
      .then((r) => r.json())
      .then((data: Credentials) => {
        setHasCredentials(
          Boolean(data.BUNGIE_API_KEY && data.BUNGIE_CLIENT_ID && data.BUNGIE_CLIENT_SECRET)
        );
      })
      .catch((e: unknown) => setError(String(e)))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await fetch(ENDPOINTS.AUTH_CREDENTIALS, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          BUNGIE_API_KEY: apiKey,
          BUNGIE_CLIENT_ID: clientId,
          BUNGIE_CLIENT_SECRET: clientSecret,
        }),
      });
      const data = await res.json();
      if ("detail" in data) {
        setError(data.detail);
      } else {
        setSuccess(data.message ?? "Credentials saved");
      }
    } catch (e: unknown) {
      setError(String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleClear = async () => {
    setError(null);
    setSuccess(null);
    try {
      const res = await fetch(`${ENDPOINTS.AUTH_CREDENTIALS}clear/`, {
        method: "POST",
      });
      const data = await res.json();
      setApiKey("");
      setClientId("");
      setClientSecret("");
      setSuccess(data.message ?? "Credentials cleared");
    } catch (e: unknown) {
      setError(String(e));
    }
  };

  return (
    <SectionPanel title="Your Credentials">
      {loading ? (
        <p className="text-sm text-slate-500">Loading current credentials…</p>
      ) : (
        <form onSubmit={handleSave} className="space-y-3">
          <div>
            <label className="mb-1 block text-sm font-medium">API Key</label>
            <input
              type="text"
              className={CLASSES.inputLg}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="e.g. abc123..."
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">OAuth Client ID</label>
            <input
              type="text"
              className={CLASSES.inputLg}
              value={clientId}
              onChange={(e) => setClientId(e.target.value)}
              placeholder="e.g. 12345"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">OAuth Client Secret</label>
            <input
              type="text"
              className={CLASSES.inputLg}
              value={clientSecret}
              onChange={(e) => setClientSecret(e.target.value)}
              placeholder="e.g. secret..."
            />
          </div>

          {hasCredentials && (
            <p className="text-xs text-green-600 dark:text-green-400">
              ✓ Credentials are configured. Edit above to update.
            </p>
          )}

          {error && <p className={CLASSES.errorBanner}>{error}</p>}
          {success && <p className={CLASSES.successBanner}>{success}</p>}

          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={saving}
              className={CLASSES.btnPrimary}
            >
              {saving ? "Saving…" : "Save"}
            </button>
            <button
              type="button"
              onClick={handleClear}
              className={CLASSES.btnDanger}
            >
              Clear
            </button>
          </div>
        </form>
      )}
    </SectionPanel>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function OAuthCredentials() {
  return (
    <FormBody
      title="OAuth Credentials"
      subtitle="Configure your Bungie API credentials. Stored locally in a .env file (never committed to git)."
    >
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <InstructionsPanel />
        <CredentialsForm />
      </div>

      <div className="mt-4">
        <a
          href="/destiny_manager/login"
          className="inline-block rounded bg-blue-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
        >
          Go to Login
        </a>
      </div>
    </FormBody>
  );
}
