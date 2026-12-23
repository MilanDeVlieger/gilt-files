import type { Look } from "../../kit/figure";
/** bake: node tools/bake.mjs examples/alcatraz/cast.ts */
export const CAST: Record<"guard" | "inmate", Look> = {
  guard: { skin: "metal", tint: "chrome", accent: "gold", top: "#25418c", topKind: "jacket", legs: "#1c2a58", hat: { kind: "police", color: "#1c2f78" }, belt: "blackchrome", shoes: "#20264a", build: 1.06 },
  inmate: { skin: "metal", tint: "copper", accent: "copper", top: "#4f83c2", topKind: "shirt", legs: "#2f4a80", hair: { color: "#4a2718" }, shoes: "#5a3a22" },
};
