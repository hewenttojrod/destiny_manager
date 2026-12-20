/**
 * useArmorSync hook.
 * Manages armor inventory sync state and auto-refresh.
 */
import { useState, useCallback, useRef, useEffect } from "react";
import { ENDPOINTS } from "../constants";
import type { SyncInventoryResponse } from "../../../shared/types";

export default function useArmorSync() {
  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState<SyncInventoryResponse | null>(
    null,
  );
  const [syncError, setSyncError] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const hasSyncedRef = useRef(false);

  const handleSync = useCallback(async () => {
    setSyncing(true);
    setSyncResult(null);
    setSyncError(null);
    try {
      const res = await fetch(ENDPOINTS.ARMOR_SYNC, { method: "POST" });
      const body: SyncInventoryResponse = await res.json();
      if (!res.ok) {
        setSyncError(
          (body as unknown as { detail?: string }).detail ??
            `HTTP ${res.status}`,
        );
      } else {
        setSyncResult(body);
        setRefreshTick((t) => t + 1);
      }
    } catch (e) {
      setSyncError(String(e));
    } finally {
      setSyncing(false);
    }
  }, []);

  // Auto-sync on mount
  useEffect(() => {
    if (!hasSyncedRef.current) {
      hasSyncedRef.current = true;
      handleSync();
    }
  }, [handleSync]);

  // Auto-refresh every 5 minutes
  useEffect(() => {
    const interval = setInterval(
      () => {
        handleSync();
      },
      5 * 60 * 1000,
    );
    return () => clearInterval(interval);
  }, [handleSync]);

  return { syncing, syncResult, syncError, refreshTick, handleSync };
}
