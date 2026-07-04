/**
 * TabBar component.
 * Reusable tab navigation with active/inactive styling.
 */

import { CLASSES } from "../constants";

type TabBarProps<T extends string> = {
  tabs: readonly T[];
  activeTab: T;
  onChange: (tab: T) => void;
  labels?: Record<T, string>;
};

export default function TabBar<T extends string>({
  tabs,
  activeTab,
  onChange,
  labels,
}: TabBarProps<T>) {
  return (
    <div className="mb-4 flex gap-1 border-b border-slate-200 dark:border-slate-700">
      {tabs.map((tab) => (
        <button
          key={tab}
          onClick={() => onChange(tab)}
          className={[
            CLASSES.tabButton,
            activeTab === tab
              ? CLASSES.tabButtonActive
              : CLASSES.tabButtonInactive,
          ].join(" ")}
        >
          {labels?.[tab] ?? tab.charAt(0).toUpperCase() + tab.slice(1)}
        </button>
      ))}
    </div>
  );
}
