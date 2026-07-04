/**
 * destiny_manager module home/landing page.
 * Displays a welcome message with links to main features.
 */
import FormBody from "@templates/form-body";
import SectionPanel from "@templates/section-panel";

const FEATURES = [
  { title: "Manifest Browser", path: "/destiny_manager/manifest", description: "Browse the Destiny 2 manifest data." },
  { title: "Armor Viewer", path: "/destiny_manager/armor-viewer", description: "Look up armor by hash ID." },
  { title: "Armor Inventory", path: "/destiny_manager/armor-inventory", description: "View and filter your synced armor." },
  { title: "Armor Generator", path: "/destiny_manager/armor-generator", description: "Generate random armor pieces." },
  { title: "API Handler", path: "/destiny_manager/api-handler", description: "Build and execute Bungie API calls." },
];

function FeatureCard({ title, path, description }: { title: string; path: string; description: string }) {
  return (
    <a
      href={path}
      className="block rounded-lg border border-slate-200 p-4 transition-colors hover:border-blue-400 hover:bg-blue-50 dark:border-slate-700 dark:hover:border-blue-500 dark:hover:bg-blue-900/20"
    >
      <h3 className="font-semibold text-slate-800 dark:text-slate-200">{title}</h3>
      <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{description}</p>
    </a>
  );
}

export default function DestinyManagerHome() {
  return (
    <FormBody title="Destiny Manager" subtitle="Destiny 2 item management via the Bungie API.">
      <SectionPanel title="Features">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ title, path, description }) => (
            <FeatureCard key={title} title={title} path={path} description={description} />
          ))}
        </div>
      </SectionPanel>
    </FormBody>
  );
}
