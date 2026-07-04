/**
 * Manifest browser page.
 * Cursor-paginated table of Destiny 2 manifest records with a JSON viewer panel.
 */
import { useEffect, useMemo, useState } from "react";

import type { ColumnDef } from "@app-types/api";
import DataGrid from "@templates/data-grid";
import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

import JsonViewer from "../core/json-viewer";
import type { ManifestRow } from "../../shared/types";

const TABLES_ENDPOINT = "/api/destiny_manager/manifest/tables/";
const DATA_ENDPOINT = "/api/destiny_manager/manifest/data/";

export default function ManifestBrowser() {
  const [selectedItem, setSelectedItem] = useState<ManifestRow | null>(null);
  const [fullData, setFullData] = useState<Record<string, unknown> | null>(null);
  const [tableFilter, setTableFilter] = useState("");
  const [tables, setTables] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(TABLES_ENDPOINT)
      .then((r) => r.json())
      .then((data: string[]) => setTables(data))
      .catch(() => setTables([]));
  }, []);

  // Fetch full item data when a row is selected
  useEffect(() => {
    let cancelled = false;

    if (!selectedItem) {
      setFullData(null);
      return;
    }

    const fetchFullData = async () => {
      setLoading(true);
      try {
        const response = await fetch(
          `/api/destiny_manager/manifest/item/?id=${selectedItem.id}`
        );
        if (cancelled) return;
        if (response.ok) {
          const item = await response.json();
          setFullData(item.data || item);
        } else {
          // Fallback to showing the summary data if full fetch fails
          setFullData(selectedItem as unknown as Record<string, unknown>);
        }
      } catch (error) {
        if (!cancelled) {
          console.error("Failed to fetch full manifest data:", error);
        }
        setFullData(selectedItem as unknown as Record<string, unknown>);
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void fetchFullData();

    return () => {
      cancelled = true;
    };
  }, [selectedItem]);

  const columns: ColumnDef<ManifestRow>[] = useMemo(
    () => [
      { key: "id", label: "ID", sortable: true },
      { key: "table", label: "Table", sortable: true },
      { key: "hash_id", label: "Hash ID", sortable: true, searchable: true, searchParamKey: "hash" },
      { key: "name", label: "Name", searchable: true, searchParamKey: "name" },
    ],
    []
  );

  const params = useMemo<Record<string, string>>(
    () => {
      const p: Record<string, string> = { limit: "1000" };
      if (tableFilter) p.table = tableFilter;
      return p;
    },
    [tableFilter]
  );

  return (
    <FormBody
      title="Manifest Browser"
      subtitle="Browse Destiny 2 manifest records. Select a row to inspect its JSON."
      className="flex flex-col overflow-hidden"
      bodyClassName="flex min-h-0 flex-1 flex-col space-y-0"
    >
      <div className="flex flex-wrap items-center gap-3 pb-4">
        <select
          className="rounded border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-600 dark:bg-slate-800"
          value={tableFilter}
          onChange={(e) => {
            setTableFilter(e.target.value);
            setSelectedItem(null);
          }}
        >
          <option value="">All Tables</option>
          {tables.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-4 lg:flex-row">
        <SectionPanel
          title="Records"
          className="flex min-h-0 flex-1 flex-col border-0 dark:border-0"
        >
          <div className="min-h-0 flex flex-1 flex-col">
            <DataGrid<ManifestRow>
              columns={columns}
              endpoint={DATA_ENDPOINT}
              rowKey="id"
              params={params}
              onRowClick={setSelectedItem}
              layoutOptions={{
                stickyHeader: true,
              }}
            />
          </div>
        </SectionPanel>

        <SectionPanel
          title="Record JSON"
          className="flex min-h-0 flex-1 flex-col border-0 dark:border-0"
        >
          <div className="min-h-0 flex-1 overflow-auto">
            {selectedItem ? (
              loading ? (
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Loading full data...
                </p>
              ) : fullData ? (
                <JsonViewer data={fullData} />
              ) : (
                <p className="text-sm text-red-500 dark:text-red-400">
                  Failed to load full record data.
                </p>
              )
            ) : (
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Select a row to view its JSON data.
              </p>
            )}
          </div>
        </SectionPanel>
      </div>
    </FormBody>
  );
}
