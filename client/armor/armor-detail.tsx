/**
 * Armor Detail page.
 * Displays detailed information about a single armor piece including manifest
 * enrichment, stats, perks, and raw manifest data.
 */
import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";

import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

import JsonViewer from "../core/json-viewer";
import TabBar from "../shared/components/tab-bar";
import BungieImage from "../shared/components/bungie-image";
import StatBar from "../shared/components/stat-bar";
import InfoGrid from "../shared/components/info-grid";
import JsonPanel from "../shared/components/json-panel";
import BackButton from "../shared/components/back-button";
import LoadingSpinner from "../shared/components/loading-spinner";
import ErrorBanner from "../shared/components/error-banner";
import useBungieApi from "../shared/hooks/use-bungie-api";
import { ENDPOINTS, ROUTES, ITEM_LOCATION_LABELS, CLASSES } from "../shared/constants";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------
type ArmorPieceDetail = {
  id: number;
  item_definition_id: number | null;
  item_hash: number;
  item_name: string;
  item_description: string;
  icon_path: string;
  screenshot_path: string;
  class_hash: number;
  class_name: string;
  slot_hash: number;
  slot_name: string;
  piece_type: number;
  tier_type: number;
  tier_name: string;
  is_exotic: boolean;
  current_stats: Record<string, number>;
  stat_tuning: Record<string, unknown>;
  set_bonus: Record<string, unknown> | null;
  mod_slots: unknown[];
  perk_slots: unknown[];
  masterwork_level: number;
  light_level_contribution: number;
  equipped: boolean;
  location: number;
  synced_at: string | null;
  manifest_data: Record<string, unknown> | null;
  manifest_stats: Record<string, number> | null;
  raw_item_data: Record<string, unknown> | null;
  stat_name_map: Record<string, string>;
  socket_type_name_map: Record<string, string>;
  sockets_data: Record<string, unknown> | null;
};

type Tab = "details" | "perks" | "manifest" | "raw";

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------
function DetailsTab({ detail }: { detail: ArmorPieceDetail }) {
  return (
    <SectionPanel title="Details">
      {/* Stat bars */}
      <div>
        <h4 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">Stats</h4>
        <div className="space-y-3">
          {Object.keys(detail.current_stats).length > 0 ? (
            Object.entries(detail.current_stats).map(([k, v]) => (
              <StatBar
                key={k}
                name={detail.stat_name_map[k] ?? `Stat ${k}`}
                value={v}
              />
            ))
          ) : (
            <p className="text-sm text-slate-500">No stat data available.</p>
          )}
        </div>
      </div>

      {/* Info grid */}
      <div className="mt-6">
        <h4 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">Item Information</h4>
        <InfoGrid
          items={[
            { label: "Item Hash", value: detail.item_hash },
            { label: "Class", value: detail.class_name || "—" },
            { label: "Tier", value: <span className={detail.is_exotic ? CLASSES.exoticText : ""}>{detail.tier_name || "—"}</span> },
            { label: "Light Level", value: detail.light_level_contribution },
            { label: "Masterwork", value: detail.masterwork_level },
            { label: "Equipped", value: detail.equipped ? "Yes" : "No" },
            { label: "Location", value: ITEM_LOCATION_LABELS[detail.location] ?? detail.location },
            { label: "Synced", value: detail.synced_at ? new Date(detail.synced_at).toLocaleString() : "—" },
          ]}
        />
      </div>

      {/* Stat tuning */}
      {Object.keys(detail.stat_tuning).length > 0 && (
        <div className="mt-6">
          <h4 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">Stat Tuning</h4>
          <div className="flex flex-wrap gap-2">
            {Object.entries(detail.stat_tuning).map(([k, v]) => {
              const displayValue = typeof v === "string" && v.match(/^\d+$/)
                ? (detail.stat_name_map[v] ?? v)
                : typeof v === "object"
                  ? JSON.stringify(v)
                  : String(v);
              return (
                <span
                  key={k}
                  className="rounded bg-slate-100 px-2 py-1 text-xs font-mono text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                >
                  {k}: {displayValue}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </SectionPanel>
  );
}

function PerksTab({ detail, socketTypeNameMap }: { detail: ArmorPieceDetail; socketTypeNameMap: Record<number, string> }) {
  const socketsData = detail.sockets_data as Record<string, unknown> | null;
  const socketEntries = socketsData?.socketEntries as Record<string, unknown>[] | undefined;
  const socketCategories = socketsData?.socketCategories as unknown[] | undefined;
  const intrinsicSockets = socketsData?.intrinsicSockets as unknown[] | undefined;
  const equippedSockets = socketsData?.sockets as Record<string, unknown>[] | undefined;

  return (
    <SectionPanel title="Perks & Sockets">
      {/* Socket Data */}
      {socketEntries && socketEntries.length > 0 && (
        <div>
          <h4 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">Socket Data JSON</h4>
          <div className="space-y-4">
            {socketEntries.map((entry, idx) => {
              const socketTypeName = socketTypeNameMap[entry.socketTypeHash as number] ?? `Socket Type ${entry.socketTypeHash}`;
              return <JsonPanel key={idx} title={`${socketTypeName} (Index: ${idx})`} data={entry} />;
            })}
          </div>
        </div>
      )}

      {socketCategories && socketCategories.length > 0 && (
        <div className="mt-6">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-400">Socket Categories</h4>
          <div className="space-y-3">
            {socketCategories.map((category, idx) => (
              <JsonPanel key={idx} title={`Category ${idx}`} data={category} />
            ))}
          </div>
        </div>
      )}

      {intrinsicSockets && intrinsicSockets.length > 0 && (
        <div className="mt-6">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-400">Intrinsic Sockets</h4>
          <div className="space-y-3">
            {intrinsicSockets.map((socket, idx) => (
              <JsonPanel key={idx} title={`Intrinsic ${idx}`} data={socket} />
            ))}
          </div>
        </div>
      )}

      {/* Other socket data fields */}
      {socketsData && (
        <>
          {Object.entries(socketsData)
            .filter(([key]) => !["socketEntries", "socketCategories", "intrinsicSockets"].includes(key))
            .map(([key, value]) => (
              <JsonPanel key={key} title={key} data={value} />
            ))}
        </>
      )}

      {/* Plug Set Manifest Data */}
      {detail.manifest_data && socketEntries && socketEntries.length > 0 && (
        <div className="mt-6">
          <h4 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">Plug Set Manifest Data</h4>
          <div className="space-y-3">
            {(() => {
              const plugSetHashes = new Set<number>();
              for (const entry of socketEntries) {
                if (entry.reusablePlugSetHash) plugSetHashes.add(entry.reusablePlugSetHash as number);
                if (entry.randomizedPlugSetHash) plugSetHashes.add(entry.randomizedPlugSetHash as number);
              }
              if (plugSetHashes.size === 0) {
                return <p className="text-sm text-slate-500">No plug set references found in socket data.</p>;
              }
              const allManifestData = detail.manifest_data as Record<string, unknown>;
              return Array.from(plugSetHashes).map((hash) => {
                const plugSetData = (allManifestData as any)?.plugSets?.[hash] || (allManifestData as any)?.definitions?.[`DestinyPlugSetDefinition_${hash}`];
                return plugSetData ? (
                  <JsonPanel key={hash} title={`Plug Set #${hash}`} data={plugSetData} />
                ) : (
                  <p key={hash} className="text-sm text-slate-500">Plug set definition not found in manifest. Hash: {hash}</p>
                );
              });
            })()}
          </div>
        </div>
      )}

      {/* Equipped Mods */}
      {equippedSockets && equippedSockets.length > 0 && (
        <div className="mt-6">
          <h4 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">Equipped Mods</h4>
          <div className="space-y-3">
            {equippedSockets.map((socket, idx) => {
              const socketTypeName = socketTypeNameMap[socket.socketTypeHash as number] ?? `Socket Type ${socket.socketTypeHash}`;
              return <JsonPanel key={idx} title={`${socketTypeName} (Index: ${idx})`} data={socket} />;
            })}
          </div>
        </div>
      )}

      {/* Perk Sockets */}
      {detail.perk_slots && detail.perk_slots.length > 0 && (
        <div className="mt-6">
          <h4 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-300">Perk Sockets</h4>
          <div className="space-y-3">
            {(() => {
              const groups = new Map<number, unknown[]>();
              for (const raw of detail.perk_slots) {
                const entry = raw as Record<string, unknown>;
                const idx = entry.socketIndex as number ?? 0;
                if (!groups.has(idx)) groups.set(idx, []);
                groups.get(idx)!.push(entry);
              }
              return Array.from(groups.entries())
                .sort(([a], [b]) => a - b)
                .map(([socketIndex, perks]) => {
                  const socketTypeName = socketTypeNameMap[socketIndex] ?? `Perk Socket ${socketIndex}`;
                  return <JsonPanel key={socketIndex} title={`${socketTypeName} (Index: ${socketIndex})`} data={perks} />;
                });
            })()}
          </div>
        </div>
      )}

      {/* Empty state */}
      {(!equippedSockets || equippedSockets.length === 0) && !detail.perk_slots?.length && (
        <p className="mt-6 text-sm text-slate-500">No socket or perk data available.</p>
      )}
    </SectionPanel>
  );
}

function ManifestTab({ detail }: { detail: ArmorPieceDetail }) {
  return (
    <SectionPanel title="Manifest Data">
      {detail.manifest_data ? (
        <JsonViewer data={detail.manifest_data} />
      ) : (
        <p className="text-sm text-slate-500">
          No manifest data linked. Run a sync to populate the manifest FK.
        </p>
      )}
      {detail.manifest_stats && Object.keys(detail.manifest_stats).length > 0 && (
        <div className="mt-4">
          <h4 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-300">Manifest Investment Stats</h4>
          <table className="w-full text-sm">
            <tbody>
              {Object.entries(detail.manifest_stats).map(([k, v]) => (
                <tr key={k} className="border-b border-slate-100 dark:border-slate-800">
                  <td className="py-1 pr-4 font-medium text-slate-600 dark:text-slate-400">
                    {detail.stat_name_map[k] ?? `Stat ${k}`}
                  </td>
                  <td className="py-1 text-right font-mono">{v}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </SectionPanel>
  );
}

function RawTab({ detail }: { detail: ArmorPieceDetail }) {
  return (
    <SectionPanel title="Raw Item Data">
      {detail.raw_item_data ? (
        <JsonViewer data={detail.raw_item_data} />
      ) : (
        <p className="text-sm text-slate-500">No raw item data available for this armor piece.</p>
      )}
    </SectionPanel>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function ArmorDetail() {
  const { piece_id } = useParams<{ piece_id: string }>();
  const [activeTab, setActiveTab] = useState<Tab>("details");

  const url = piece_id ? `${ENDPOINTS.ARMOR_DETAIL}?piece_id=${piece_id}` : null;
  const { data: detail, loading, error, refetch } = useBungieApi<ArmorPieceDetail>(url);

  // Build socket type name map from backend
  const socketTypeNameMap: Record<number, string> = useMemo(() => {
    if (!detail?.socket_type_name_map) return {};
    const result: Record<number, string> = {};
    for (const [hash, name] of Object.entries(detail.socket_type_name_map)) {
      result[Number(hash)] = name as string;
    }
    return result;
  }, [detail?.socket_type_name_map]);

  if (loading) {
    return <LoadingSpinner title="Armor Detail" />;
  }

  if (error || !detail) {
    return (
      <FormBody title="Armor Detail" subtitle="Error loading armor piece">
        <ErrorBanner message={error ?? "Armor piece not found."} onRetry={refetch} />
        <div className="mt-3">
          <BackButton label="← Back to Inventory" to={ROUTES.ARMOR_INVENTORY} />
        </div>
      </FormBody>
    );
  }

  return (
    <FormBody
      title="Armor Detail"
      subtitle={`${detail.item_name} — ${detail.slot_name}`}
    >
      <BackButton label="← Back to Inventory" />

      {/* Header */}
      <SectionPanel className="mt-4">
        <div className="flex items-start gap-4">
          {detail.icon_path && (
            <BungieImage path={detail.icon_path} className="h-16 w-16 rounded object-contain" />
          )}
          <div className="flex-1">
            <h3 className={`text-lg font-semibold ${detail.is_exotic ? CLASSES.exoticText : ""}`}>
              {detail.item_name}
            </h3>
            <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-sm text-slate-600 dark:text-slate-400">
              <span>Slot: {detail.slot_name}</span>
              <span>Tier: {detail.tier_name}</span>
              {detail.class_name && <span>Class: {detail.class_name}</span>}
              <span>Light: {detail.light_level_contribution}</span>
              <span>MW: {detail.masterwork_level}</span>
              <span>Location: {ITEM_LOCATION_LABELS[detail.location] ?? detail.location}</span>
              <span>Equipped: {detail.equipped ? "Yes" : "No"}</span>
              <span>Hash: {detail.item_hash}</span>
              {detail.synced_at && <span>Synced: {new Date(detail.synced_at).toLocaleString()}</span>}
            </div>
            {detail.item_description && (
              <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">{detail.item_description}</p>
            )}
            {detail.screenshot_path && (
              <BungieImage path={detail.screenshot_path} className="mt-3 max-h-48 rounded object-contain" loading="lazy" />
            )}
          </div>
        </div>
      </SectionPanel>

      {/* Tabs */}
      <TabBar
        tabs={["details", "perks", "manifest", "raw"] as const}
        activeTab={activeTab}
        onChange={setActiveTab}
        labels={{ details: "Details", perks: "Perks", manifest: "Manifest", raw: "Raw Data" }}
      />

      {/* Tab content */}
      {activeTab === "details" && <DetailsTab detail={detail} />}
      {activeTab === "perks" && <PerksTab detail={detail} socketTypeNameMap={socketTypeNameMap} />}
      {activeTab === "manifest" && <ManifestTab detail={detail} />}
      {activeTab === "raw" && <RawTab detail={detail} />}
    </FormBody>
  );
}
