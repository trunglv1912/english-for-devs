import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { productName } from "@/platform/product";
import { QueryProvider } from "@/platform/query";
import { appearanceBootScript } from "@/platform/theme";
import { tokenColor } from "@/platform/tokens.server";
import "@/styles/tokens.css";
import "@/styles/global.css";

export const metadata: Metadata = {
  title: productName,
  applicationName: productName,
  icons: { icon: "/icons/icon-192.png", apple: "/icons/apple-touch-icon.png" },
  appleWebApp: { capable: true, title: productName, statusBarStyle: "default" },
  referrer: "no-referrer",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: tokenColor("color-surface", "light") },
    { media: "(prefers-color-scheme: dark)", color: tokenColor("color-surface", "dark") },
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme="system" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: appearanceBootScript }} />
      </head>
      <body>
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  );
}
