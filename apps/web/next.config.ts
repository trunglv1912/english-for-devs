import type { NextConfig } from "next";

const API_ORIGIN = "http://127.0.0.1:8000";
const isDev = process.env.NODE_ENV === "development";

const config: NextConfig = {
  output: isDev ? undefined : "export",
  trailingSlash: true,
  reactStrictMode: true,
  poweredByHeader: false,
  images: { unoptimized: true },
  ...(isDev && {
    rewrites: async () => [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }],
  }),
};

export default config;
