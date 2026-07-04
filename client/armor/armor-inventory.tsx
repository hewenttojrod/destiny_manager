/**
 * Armor Inventory page.
 * Syncs the authenticated user's Destiny 2 armor from Bungie and displays
 * it in a filterable grid with class toggle buttons.
 * Clicking a row opens the armor detail view.
 */
import { useEffect, useState, useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";

import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";
import DataGrid from "@templates/data-grid";

import type { ColumnDef } from "@app-types/api";
import type {
  ArmorInventoryItem,
  ClassDefinition,
  StatDefinition,
} from "../../shared/types";

import BungieImage from "../shared/components/bungie-image";
import FilterButtons from "../shared/components/filter-buttons";
import ErrorBanner from "../shared/components/error-banner";
import useArmorSync from "../shared/hooks/use-armor-sync";
import { ENDPOINTS, ROUTES, ITEM_LOCATION_LABELS, CLASSES } from "../shared/constants";

// ---------------------------------------------------------------------------
// Tab state
// ---------------------------------------------------------------------------
type InventoryTab = "active" | "deleted";

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------
function SyncPanel({
  syncing,
  syncResult,
  syncError,
  onSync,
}: {
  syncing: boolean;
  syncResult: { items_synced: number; armor_synced: number; soft_deleted: number } | null;
  syncError: string | null;
  onSync: () => void;
}) {
  return (
    <SectionPanel title="Sync">
      <div className="flex flex-wrap items-center gap-3">
        <button
          className="rounded bg-green-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
          onClick={onSync}
          disabled={syncing}
        >
          {syncing ? "Syncing…" : "Sync Inventory"}
        </button>
        {syncResult && (
          <span className="text-sm text-slate-600 dark:text-slate-400">
            Synced {syncResult.items_synced} items ({syncResult.armor_synced} armor,{" "}
            {syncResult.soft_deleted} removed)
          </span>
        )}
        {syncError && (
          <span className="text-sm text-red-600 dark:text-red-400">{syncError}</span>
        )}
      </div>
    </SectionPanel>
  );
}

function ClassFilterPanel({
  classes,
  activeClassHashes,
  onToggle,
  onClear,
}: {
  classes: ClassDefinition[];
  activeClassHashes: Set<number>;
  onToggle: (hash: number | string) => void;
  onClear: () => void;
}) {
  return (
    <SectionPanel title="Filter by Class">
      <FilterButtons
        options={classes.map((c) => ({ label: c.class_name, value: c.class_hash }))}
        activeValues={activeClassHashes}
        onToggle={onToggle}
        onClear={onClear}
      />
    </SectionPanel>
  );
}

function InventoryTabs({
  tab,
  onChange,
}: {
  tab: InventoryTab;
  onChange: (t: InventoryTab) => void;
}) {
  return (
    <div className="mb-4 flex gap-2 border-b border-slate-200 dark:border-slate-700">
      {(["active", "deleted"] as InventoryTab[]).map((t) => (
        <button
          key={t}
          onClick={() => onChange(t)}
          className={[
            "pb-2 text-sm font-medium capitalize",
            tab === t
              ? "border-b-2 border-blue-600 text-blue-600"
              : "text-slate-500 hover:text-slate-700 dark:text-slate-400",
          ].join(" ")}
        >
          {t === "active" ? "Active" : "Recently Deleted"}
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function ArmorInventory() {
  const navigate = useNavigate();
  const [classes, setClasses] = useState<ClassDefinition[]>([]);
  const [statDefs, setStatDefs] = useState<StatDefinition[]>([]);
  const [activeClassHashes, setActiveClassHashes] = useState<Set<number>>(new Set());
  const [tab, setTab] = useState<InventoryTab>("active");
  const [loadError, setLoadError] = useState<string | null>(null);

  const { syncing, syncResult, syncError, refreshTick, handleSync } = useArmorSync();

  // Load class and stat definitions in parallel on mount
  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch(ENDPOINTS.ARMOR_CLASSES).then((r) => r.json()),
      fetch(ENDPOINTS.ARMOR_STAT_DEFS).then((r) => r.json()),
    ])
      .then(([classData, statData]: [ClassDefinition[], StatDefinition[]]) => {
        if (cancelled) return;
        setClasses(classData);
        setStatDefs(statData);
        setActiveClassHashes(new Set(classData.map((c) => c.class_hash)));
      })
      .catch((err) => {
        if (!cancelled) setLoadError(String(err));
      });
    return () => { cancelled = true; };
  }, []);

  const toggleClass = useCallback((hash: number | string) => {
    const numHash = typeof hash === "string" ? Number(hash) : hash;
    setActiveClassHashes((prev) => {
      const next = new Set(prev);
      if (next.has(numHash)) {
        next.delete(numHash);
      } else {
        next.add(numHash);
      }
      return next;
    });
  }, []);

  const clearClasses = useCallback(() => {
    setActiveClassHashes(new Set());
  }, []);

  // Build query params for DataGrid
  const params: Record<string, string> = useMemo(
    () => ({
      include_deleted: tab === "deleted" ? "true" : "false",
      ...(activeClassHashes.size > 0
        ? { class_hashes: [...activeClassHashes].join(",") }
        : {}),
    }),
    [tab, activeClassHashes]
  );

  // Build stat columns dynamically
  const statColumns: ColumnDef<ArmorInventoryItem>[] = useMemo(
    () =>
      statDefs.slice(0, 6).map((s) => ({
        key: `stat_${s.stat_hash}` as keyof ArmorInventoryItem,
        label: s.stat_abbrev,
        width: "60px",
        render: (_value, row) => {
          const val = (row.current_stats ?? {})[String(s.stat_hash)];
          return val != null ? String(val) : "–";
        },
      })),
    [statDefs]
  );

  const columns: ColumnDef<ArmorInventoryItem>[] = useMemo(
    () => [
      {
        key: "item_name",
        label: "Name",
        render: (_value, row) => (
          <div className="flex items-center gap-2">
            {row.icon_path && (
              <BungieImage path={row.icon_path} className="h-8 w-8 rounded" />
            )}
            <span className={row.is_exotic ? CLASSES.exoticText : ""}>
              {row.item_name}
            </span>
          </div>
        ),
      },
      {
        key: "slot_name",
        label: "Slot",
        render: (_value, row) => row.slot_name || String(row.slot_hash),
      },
      {
        key: "tier_name",
        label: "Tier",
        render: (_value, row) => row.tier_name || String(row.tier_type),
      },
      { key: "light_level_contribution", label: "Light" },
      { key: "masterwork_level", label: "MW" },
      {
        key: "location",
        label: "Location",
        render: (_value, row) =>
          ITEM_LOCATION_LABELS[row.location] ?? String(row.location),
      },
      {
        key: "equipped",
        label: "Equipped",
        render: (_value, row) => (row.equipped ? "Yes" : "No"),
      },
      ...statColumns,
    ],
    [statColumns]
  );

  return (
    <FormBody
      title="Armor Inventory"
      subtitle="View and filter your synced Destiny 2 armor."
    >
      {loadError && <ErrorBanner message={`Failed to load definitions: ${loadError}`} />}

      <SyncPanel
        syncing={syncing}
        syncResult={syncResult}
        syncError={syncError}
        onSync={handleSync}
      />

      {classes.length > 0 && (
        <ClassFilterPanel
          classes={classes}
          activeClassHashes={activeClassHashes}
          onToggle={toggleClass}
          onClear={clearClasses}
        />
      )}

      <InventoryTabs tab={tab} onChange={setTab} />

      <DataGrid<ArmorInventoryItem>
        key={`${tab}-${refreshTick}`}
        endpoint={ENDPOINTS.ARMOR_INVENTORY}
        columns={columns}
        params={params}
        onRowClick={(row) => navigate(`${ROUTES.ARMOR_DETAIL}/${row.id}`)}
        layoutOptions={{ stickyHeader: true, maxHeight: "calc(100vh - 360px)" }}
      />
    </FormBody>
  );
}
