import type { NextConfig } from "next";



const nextConfig: NextConfig = {
  /* config options here */
  async rewrites() {
    return [{ source: "/api/:ruta*", destination: "http://localhost:8000/:ruta*" }];
  },
    experimental: {
    proxyTimeout: 120000,
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
