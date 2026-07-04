import type { NextConfig } from "next";

// All /api/* calls are same-origin and proxied to the Grue backend.
// The frontend never talks to IGN/BAN directly (tiles included).
const BACKEND_URL = process.env.GRUE_BACKEND_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${BACKEND_URL}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
