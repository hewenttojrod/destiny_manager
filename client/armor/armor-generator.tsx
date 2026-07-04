/**
* Armor generator page.
* Generates random Destiny 2 armor pieces and displays them in a sortable table.
*/
import { useMemo, useState } from "react";

import type { ColumnDef } from "@app-types/api";
import DataGrid from "@templates/data-grid";
import FormBody from "@templates/form-body";

import type { ArmorPiece } from "../../shared/types";
import { ENDPOINTS, CLASSES } from "../shared/constants";

export default function ArmorGenerator() {
const [count, setCount] = useState(500);
const [refreshTick, setRefreshTick] = useState(0);

const endpoint = `${ENDPOINTS.ARMOR_GENERATE}?count=${count}`;

const columns: ColumnDef<ArmorPiece>[] = useMemo(
() => [
{ key: "id", label: "#", sortable: true },
{ key: "piece_type", label: "Piece", sortable: true },
{ key: "archetype", label: "Archetype", sortable: true },
{ key: "tier", label: "Tier", sortable: true },
{ key: "stat_focus", label: "Focus", sortable: true },
{
key: "stats",
label: "Stats",
render: (_val, row) => (
<code className="text-xs">
{Object.entries(row.stats as Record<string, number>)
.filter(([, v]) => v > 0)
.map(([k, v]) => `${k}:${v}`)
.join(" ")}
</code>
),
},
{ key: "masterwork_level", label: "MW" },
],
[]
);

return (
<FormBody
title="Armor Generator"
subtitle="Randomly generated Destiny 2 armor pieces."
>
<div className="mb-4 flex items-center gap-3">
<label className="text-sm font-medium">
Count:
<input
type="number"
min={1}
max={1000}
value={count}
onChange={(e) => setCount(Number(e.target.value))}
className={`ml-2 w-24 ${CLASSES.input}`}
/>
</label>
<button
className={CLASSES.btnPrimary}
onClick={() => setRefreshTick((t) => t + 1)}
>
Regenerate
</button>
</div>

<DataGrid<ArmorPiece>
columns={columns}
endpoint={endpoint}
rowKey="id"
key={refreshTick}
/>
</FormBody>
);
}
