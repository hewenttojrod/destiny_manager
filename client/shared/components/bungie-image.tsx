/**
 * BungieImage component.
 * Renders an image from the Bungie CDN with proper base URL.
 */

import { BUNGIE_IMAGE_BASE } from "../constants";

type BungieImageProps = {
  path: string;
  alt?: string;
  className?: string;
  loading?: "eager" | "lazy";
};

export default function BungieImage({
  path,
  alt = "",
  className = "",
  loading = "lazy",
}: BungieImageProps) {
  if (!path) return null;

  return (
    <img
      src={`${BUNGIE_IMAGE_BASE}${path}`}
      alt={alt}
      className={className}
      loading={loading}
    />
  );
}
