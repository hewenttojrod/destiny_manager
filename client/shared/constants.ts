/**
 * Shared constants for the destiny_manager module.
 * Centralizes repeated values across all pages.
 */

// ---------------------------------------------------------------------------
// ItemLocation labels — all 5 Bungie ItemLocation enum values
// ---------------------------------------------------------------------------
export const ITEM_LOCATION_LABELS: Record<number, string> = {
  0: "Equipped",
  1: "Inventory",
  2: "Vault",
  3: "Vendor",
  4: "Postmaster",
};

// ---------------------------------------------------------------------------
// Tier type labels
// ---------------------------------------------------------------------------
export const TIER_LABELS: Record<string, string> = {
  "1": "Common",
  "2": "Uncommon",
  "3": "Rare",
  "4": "Legendary",
  "5": "Exotic",
};

// ---------------------------------------------------------------------------
// Bungie image base URL
// ---------------------------------------------------------------------------
export const BUNGIE_IMAGE_BASE = "https://www.bungie.net";

// ---------------------------------------------------------------------------
// API endpoints
// ---------------------------------------------------------------------------
export const ENDPOINTS = {
  ARMOR_VIEWER: "/api/destiny_manager/armor/viewer/",
  ARMOR_SYNC: "/api/destiny_manager/armor/sync/",
  ARMOR_INVENTORY: "/api/destiny_manager/armor/inventory/",
  ARMOR_DETAIL: "/api/destiny_manager/armor/detail/",
  ARMOR_CLASSES: "/api/destiny_manager/armor/classes/",
  ARMOR_SLOTS: "/api/destiny_manager/armor/slots/",
  ARMOR_STAT_DEFS: "/api/destiny_manager/armor/stat-defs/",
  ARMOR_GENERATE: "/api/destiny_manager/armor/generate/",
  BUNGIE_CALL: "/api/destiny_manager/bungie/call/",
  BUNGIE_COMPONENTS: "/api/destiny_manager/bungie/components/",
  AUTH_LOGIN_URL: "/api/destiny_manager/auth/login-url/",
  AUTH_CREDENTIALS: "/api/destiny_manager/auth/credentials/",
} as const;

// ---------------------------------------------------------------------------
// Route paths
// ---------------------------------------------------------------------------
export const ROUTES = {
  ARMOR_DETAIL: "/destiny_manager/armor-detail",
  ARMOR_INVENTORY: "/destiny_manager/armor-inventory",
} as const;

// ---------------------------------------------------------------------------
// Common Tailwind class snippets
// ---------------------------------------------------------------------------
export const CLASSES = {
  input:
    "rounded border border-slate-300 px-2 py-1.5 text-sm dark:border-slate-600 dark:bg-slate-800",
  inputLg:
    "w-full rounded border border-slate-300 px-2 py-1.5 text-sm dark:border-slate-600 dark:bg-slate-800",
  btnPrimary:
    "rounded bg-blue-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50",
  btnSecondary:
    "rounded bg-slate-200 px-4 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-300 dark:bg-slate-700 dark:text-slate-200 dark:hover:bg-slate-600",
  btnDanger:
    "rounded border border-red-300 px-4 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50 dark:border-red-700 dark:text-red-400 dark:hover:bg-red-900/20",
  errorBanner:
    "rounded bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-900/30 dark:text-red-400",
  successBanner:
    "rounded bg-green-50 px-3 py-2 text-sm text-green-700 dark:bg-green-900/30 dark:text-green-400",
  tabButton:
    "px-3 py-1.5 text-sm capitalize",
  tabButtonActive:
    "border-b-2 border-blue-500 font-semibold text-blue-600 dark:text-blue-400",
  tabButtonInactive:
    "text-slate-500 hover:text-slate-800 dark:hover:text-slate-200",
  loadingSpinner:
    "animate-spin rounded-full h-8 w-8 border-2 border-blue-600 border-t-transparent",
  exoticText:
    "text-yellow-600 dark:text-yellow-400",
} as const;
