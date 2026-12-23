import type { Look } from "../../kit/figure";
export const CAST: Record<"boss" | "digger" | "guard", Look> = {
  boss: { skin: "metal", tint: "gold", accent: "gold", top: "#c4121a", topKind: "suit", inner: "#f3dcae", legs: "#2a2f55", hair: { color: "#5a2c18" }, shoes: "#7a3a1a" },
  digger: { skin: "metal", tint: "copper", accent: "copper", top: "#46568c", topKind: "hoodie", legs: "#4a3a6a", mask: "#39415f", gloves: "copper", headlamp: true, shoes: "#3a3d4a" },
  guard: { skin: "metal", tint: "chrome", accent: "gold", top: "#25418c", topKind: "jacket", legs: "#1c2a58", hat: { kind: "police", color: "#1c2f78" }, belt: "blackchrome", shoes: "#20264a", build: 1.06 },
};
