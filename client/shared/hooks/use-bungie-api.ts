/**
 * useBungieApi hook.
 * Generic hook for fetching from a Bungie API endpoint with loading/error state.
 */
import { useEffect, useState, useCallback, useRef } from "react";

function useBungieApi<T>(url: string | null, initialLoading = true) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(initialLoading);
  const [error, setError] = useState<string | null>(null);

  const cancelledRef = useRef(false);

  const doFetch = useCallback(async () => {
    if (!url) return;
    cancelledRef.current = false;

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(url);
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error((body as { detail?: string }).detail ?? `HTTP ${res.status}`);
      }
      const json: T = await res.json();
      if (!cancelledRef.current) {
        setData(json);
        setLoading(false);
      }
    } catch (e) {
      if (!cancelledRef.current) {
        setError(e instanceof Error ? e.message : String(e));
        setLoading(false);
      }
    }
  }, [url]);

  useEffect(() => {
    if (!url) return;
    void doFetch();
    return () => {
      cancelledRef.current = true;
    };
  }, [url, doFetch]);

  const refetch = useCallback(async () => {
    setError(null);
    await doFetch();
  }, [doFetch]);

  return { data, loading, error, refetch };
}

export default useBungieApi;
