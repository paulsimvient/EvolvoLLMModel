/** Injected at build time — used to detect stale frontend assets. */
export const FRONTEND_BUILD_ID =
  typeof __EVO_BUILD_ID__ !== "undefined" ? __EVO_BUILD_ID__ : "dev";
export const FRONTEND_BUILD_TIME =
  typeof __EVO_BUILD_TIME__ !== "undefined" ? __EVO_BUILD_TIME__ : "unknown";

declare const __EVO_BUILD_ID__: string;
declare const __EVO_BUILD_TIME__: string;
