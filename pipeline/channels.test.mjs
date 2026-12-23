import test from "node:test"; import assert from "node:assert/strict"; process.env.BUFFER_API_KEY = "k";
const orgs = { a: [["n1", "Norb Learns", "youtube"], ["n2", "norblearns", "tiktok"]], b: [["n3", "norblearns", "instagram"], ["g1", "Gilt Files", "youtube"], ["g2", "giltfiles", "tiktok"]] };
globalThis.fetch = async (_, o) => { const { query, variables: v } = JSON.parse(o.body); return new Response(JSON.stringify({ data: /account/.test(query) ? { account: { organizations: Object.keys(orgs).map((id) => ({ id, name: id })) } } : { channels: orgs[v.i.organizationId].map(([id, name, service]) => ({ id, name, service, isDisconnected: false })) } })); };
const { channels } = await import("./buffer.mjs");
test("only the own channels are used, also when another channel comes first", async () => { const r = await channels("gilt"); assert.equal(r.org, "b"); assert.deepEqual(Object.entries(r.channels).map(([k, c]) => [k, c.id]), [["youtube", "g1"], ["tiktok", "g2"]]); });
test("no match means no channel, never a guess", async () => { assert.deepEqual((await channels("zzz")).channels, {}); await assert.rejects(channels("")); await assert.rejects(channels(undefined)); });
