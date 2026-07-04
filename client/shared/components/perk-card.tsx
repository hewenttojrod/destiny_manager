/**
 * PerkCard component.
 * Renders a single perk with its details and unlock requirements.
 */

import BungieImage from "./bungie-image";

type PerkCardProps = {
  perkName: string;
  description: string;
  icon?: string;
  isActive: boolean;
  perkHash?: number;
  categoryHashes?: number[];
  unlockFactors?: Array<{ type: string; value: unknown }>;
};

export default function PerkCard({
  perkName,
  description,
  icon,
  isActive,
  perkHash,
  categoryHashes,
  unlockFactors,
}: PerkCardProps) {
  return (
    <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-700">
      <div className="flex items-start gap-3">
        {icon && (
          <BungieImage
            path={icon}
            className="h-12 w-12 rounded border border-slate-300 dark:border-slate-600"
          />
        )}

        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h4
              className={`font-semibold ${
                isActive ? "" : "text-slate-500"
              }`}
            >
              {perkName}
            </h4>
            {!isActive && (
              <span className="rounded bg-orange-100 px-2 py-0.5 text-xs font-semibold text-orange-700 dark:bg-orange-900/40 dark:text-orange-300">
                Inactive
              </span>
            )}
          </div>

          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            {description}
          </p>
        </div>
      </div>

      {(perkHash !== undefined || categoryHashes?.length) && (
        <div className="mt-3 grid gap-2 text-sm">
          {perkHash !== undefined && (
            <div>
              <span className="font-semibold">Perk Hash:</span>{" "}
              <code>{perkHash}</code>
            </div>
          )}
          {categoryHashes && categoryHashes.length > 0 && (
            <div>
              <span className="font-semibold">Category Hashes:</span>{" "}
              {categoryHashes.join(", ")}
            </div>
          )}
        </div>
      )}

      {unlockFactors && unlockFactors.length > 0 && (
        <div className="mt-3 rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
          <div className="text-xs font-semibold uppercase text-slate-500">
            Unlock Requirements:
          </div>
          <ul className="mt-1 space-y-1 text-sm">
            {unlockFactors.map((factor, fIdx) => (
              <li key={fIdx} className="font-mono">
                {factor.type}: {String(factor.value)}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
