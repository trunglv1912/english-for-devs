import type { MetadataRoute } from "next";
import { t } from "@/platform/copy";
import { productName } from "@/platform/product";
import { tokenColor } from "@/platform/tokens.server";

export const dynamic = "force-static";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: productName,
    short_name: productName,
    description: t("auth.signIn.subtitle"),
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: tokenColor("color-bg", "light"),
    theme_color: tokenColor("color-surface", "light"),
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icons/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
