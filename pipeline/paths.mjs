// Needs nothing but Node, so that the small jobs can run without installing packages.
import path from "node:path"; import { fileURLToPath } from "node:url";
export const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
export const okId = (id) => { if (!/^[a-z0-9][a-z0-9-]{1,60}$/.test(id ?? "")) throw new Error("bad episode id: " + id); return id; };
