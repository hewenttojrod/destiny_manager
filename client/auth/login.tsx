/**
* Login page for Bungie OAuth.
* Fetches the Bungie authorization URL and redirects immediately.
*/
import { useEffect, useState } from "react";

import FormBody from "@templates/form-body";
import ErrorBanner from "../shared/components/error-banner";
import { ENDPOINTS } from "../shared/constants";

export default function Login() {
const [error, setError] = useState<string | null>(null);

useEffect(() => {
fetch(ENDPOINTS.AUTH_LOGIN_URL)
.then((r) => r.json())
.then((data: { auth_url?: string; detail?: string }) => {
if (data.auth_url) {
window.location.href = data.auth_url;
} else {
setError(data.detail ?? "Failed to obtain Bungie OAuth URL");
}
})
.catch((e: unknown) => setError(String(e)));
}, []);

return (
<FormBody title="Login with Bungie" subtitle="Redirecting to Bungie OAuth…">
{error ? (
<ErrorBanner message={error} />
) : (
<p className="text-sm text-slate-500 dark:text-slate-400">Connecting to Bungie.net…</p>
)}
</FormBody>
);
}
