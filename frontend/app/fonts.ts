import localFont from "next/font/local";

// Self-hosted variable fonts (latin subset, includes Œ/œ — French-complete).
// Downloaded from Google Fonts at build setup; no runtime request leaves the app.

/** Display — headlines only, weight 500–600, tight tracking. */
export const schibsted = localFont({
  src: "../fonts/schibsted-grotesk-latin.woff2",
  weight: "400 900",
  variable: "--font-display",
  display: "swap",
});

/** Body/UI. */
export const inter = localFont({
  src: "../fonts/inter-latin.woff2",
  weight: "100 900",
  variable: "--font-body",
  display: "swap",
});

/** Data — parcel refs, surfaces, distances, article numbers. */
export const jetbrainsMono = localFont({
  src: "../fonts/jetbrains-mono-latin.woff2",
  weight: "100 800",
  variable: "--font-data",
  display: "swap",
  // Below-the-fold / secondary text: don't compete with the display font.
  preload: false,
});

/** Serif — reserved for the Instructeur's letter. Nowhere else. */
export const sourceSerif = localFont({
  src: [
    { path: "../fonts/source-serif-4-latin.woff2", weight: "200 900", style: "normal" },
    { path: "../fonts/source-serif-4-latin-italic.woff2", weight: "200 900", style: "italic" },
  ],
  variable: "--font-letter",
  display: "swap",
  preload: false,
});
