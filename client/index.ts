/**
 * destiny_manager module entry point.
 * Exports routes for all destiny_manager pages and the navigation sidebar item.
 *
 * Routes:
 *    destiny_manager/home         - home
 *    destiny_manager/manifest     - manifest browser
 *    destiny_manager/armor-viewer - armor viewer
 *    destiny_manager/armor-inventory - armor inventory grid
 *    destiny_manager/armor-detail/:id - armor piece detail view
 *    destiny_manager/armor-generator - armor generator
 *    destiny_manager/api-handler  - Bungie API call builder
 *    destiny_manager/bungio-explorer - BungIO API explorer
 *    destiny_manager/login        - OAuth login
 */

import type { SidebarNavItem, ModuleRoute } from "@app-types/navigation";

export const base_route = "/destiny_manager";

export const routes: ModuleRoute[] = [
  {
    path: base_route,
    load: () => import("./home"),
  },
  {
    path: `${base_route}/manifest`,
    load: () => import("./manifest/manifest-browser"),
  },
  {
    path: `${base_route}/armor-viewer`,
    load: () => import("./armor/armor-viewer"),
  },
  {
    path: `${base_route}/armor-inventory`,
    load: () => import("./armor/armor-inventory"),
  },
  {
    path: `${base_route}/armor-detail/:piece_id`,
    load: () => import("./armor/armor-detail"),
  },
  {
    path: `${base_route}/armor-generator`,
    load: () => import("./armor/armor-generator"),
  },
  {
    path: `${base_route}/api-handler`,
    load: () => import("./bungie/api-handler"),
  },
  {
    path: `${base_route}/bungio-explorer`,
    load: () => import("./bungie/bungio-api-explorer"),
  },
  {
    path: `${base_route}/login`,
    load: () => import("./auth/login"),
  },
  {
    path: `${base_route}/oauth-credentials`,
    load: () => import("./auth/oauth-credentials"),
  },
];

export const navItem: SidebarNavItem = {
  id: "destiny-manager",
  title: "Destiny Manager",
  section: "module",
  order: 300,
  children: [
    {
      id: "destiny-manager-home",
      title: "Home",
      path: base_route,
      section: "module",
      order: 301,
    },
    {
      id: "destiny-manager-manifest",
      title: "Manifest Browser",
      path: `${base_route}/manifest`,
      section: "module",
      order: 302,
    },
    {
      id: "destiny-manager-armor-viewer",
      title: "Armor Viewer",
      path: `${base_route}/armor-viewer`,
      section: "module",
      order: 303,
    },
    {
      id: "destiny-manager-armor-inventory",
      title: "Armor Inventory",
      path: `${base_route}/armor-inventory`,
      section: "module",
      order: 303.5,
    },
    {
      id: "destiny-manager-armor-generator",
      title: "Armor Generator",
      path: `${base_route}/armor-generator`,
      section: "module",
      order: 304,
    },
    {
      id: "destiny-manager-api-handler",
      title: "API Handler",
      path: `${base_route}/api-handler`,
      section: "module",
      order: 305,
    },
    {
      id: "destiny-manager-login",
      title: "Login",
      path: `${base_route}/login`,
      section: "module",
      order: 306,
    },
    {
      id: "destiny-manager-oauth-credentials",
      title: "OAuth Credentials",
      path: `${base_route}/oauth-credentials`,
      section: "module",
      order: 307,
    },
    {
      id: "destiny-manager-bungio-explorer",
      title: "BungIO Explorer",
      path: `${base_route}/bungio-explorer`,
      section: "module",
      order: 308,
    },
  ],
};
