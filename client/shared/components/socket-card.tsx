/**
 * SocketCard component.
 * Renders a single socket with its plug information.
 */

import BungieImage from "./bungie-image";

type SocketCardProps = {
  socketName: string;
  socketDescription?: string;
  isEnabled: boolean;
  plugName: string;
  plugDescription?: string;
  plugIcon?: string;
  plugStats?: Record<string, number>;
};

export default function SocketCard({
  socketName,
  socketDescription,
  isEnabled,
  plugName,
  plugDescription,
  plugIcon,
  plugStats,
}: SocketCardProps) {
  return (
    <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-700">
      <div className="flex items-start justify-between">
        <div>
          <h4 className="font-semibold">{socketName}</h4>
          {socketDescription && (
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              {socketDescription}
            </p>
          )}
        </div>
        <span
          className={`rounded px-2 py-1 text-xs font-semibold ${
            isEnabled
              ? "bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300"
              : "bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-300"
          }`}
        >
          {isEnabled ? "Enabled" : "Disabled"}
        </span>
      </div>

      <div className="mt-4 rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
        <div className="font-semibold">Plugged Item:</div>

        {plugIcon && (
          <BungieImage
            path={plugIcon}
            className="mt-2 h-12 w-12 rounded border border-slate-300 dark:border-slate-600"
          />
        )}

        <div className="mt-2">
          <div
            className={`font-medium ${
              plugName === "Empty" ? "text-slate-500" : ""
            }`}
          >
            {plugName}
          </div>
          {plugDescription && (
            <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
              {plugDescription}
            </p>
          )}
        </div>

        {plugStats && Object.keys(plugStats).length > 0 && (
          <div className="mt-3">
            <div className="text-xs font-semibold uppercase text-slate-500">
              Plug Stats:
            </div>
            <div className="mt-1 grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
              {Object.entries(plugStats).map(([statHash, value]) => (
                <div key={statHash} className="font-mono">
                  {statHash}: +{value}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
