export type ManifestRow = {
  id: number;
  hash_id: number;
  table: string;
  name: string;
  thumbnail_image: string;
  created_at: string;
  updated_at: string;
};

export type ArmorPiece = {
  id: number;
  piece_type: string;
  archetype: string;
  tier: number;
  stat_focus: string | null;
  stats: Record<string, number>;
  masterwork_level: number;
};

export type BungieComponentDefinition = {
  value: number;
  label: string;
};

export type AuthStatus = {
  authenticated: boolean;
  has_credentials: boolean;
  has_profile?: boolean;
  display_name?: string;
  membership_id?: string;
};

export type ArmorInventoryItem = {
  id: number;
  item_hash: number;
  item_name: string;
  icon_path: string;
  class_hash: number;
  slot_hash: number;
  slot_name: string;
  piece_type: number;
  tier_type: number;
  tier_name: string;
  is_exotic: boolean;
  current_stats: Record<string, number>;
  base_stats: Record<string, number>;
  stat_tuning: Record<string, unknown>;
  set_bonus: Record<string, unknown> | null;
  mod_slots: unknown[];
  perk_slots: unknown[];
  masterwork_level: number;
  light_level_contribution: number;
  equipped: boolean;
  location: number;
  is_deleted: boolean;
  deleted_at: string | null;
};

export type ClassDefinition = {
  class_hash: number;
  class_name: string;
  icon_path: string;
};

export type StatDefinition = {
  stat_hash: number;
  stat_name: string;
  stat_abbrev: string;
};

export type SyncInventoryResponse = {
  status: string;
  items_synced: number;
  armor_synced: number;
  soft_deleted: number;
  detail?: string;
};
