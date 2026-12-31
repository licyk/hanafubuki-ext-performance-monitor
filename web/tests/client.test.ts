import { expect, test } from "bun:test";
import { readSnapshots } from "../src/app/client";

test("stream parser handles split JSON, UTF-8 and heartbeat records", async () => {
  const value = { revision: 1, packet: { session: "test", seq: 1 }, settings: { volume: "磁盘" } };
  const bytes = new TextEncoder().encode(`: heartbeat\n\ndata: ${JSON.stringify(value)}\n\ndata: ${JSON.stringify({ ...value, revision: 2 })}\n\n`);
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      // Single-byte chunks guarantee multibyte UTF-8 and record boundaries split.
      for (const byte of bytes) controller.enqueue(new Uint8Array([byte]));
      controller.close();
    },
  });
  const received = [];
  for await (const event of readSnapshots(stream)) received.push(event);
  expect(received).toEqual([value, { ...value, revision: 2 }]);
});

test("malformed stream records fail fast instead of poisoning state", async () => {
  const stream = new ReadableStream<Uint8Array>({ start(controller) {
    controller.enqueue(new TextEncoder().encode("data: malformed\n\n"));
    controller.close();
  }});
  const receive = async () => { for await (const _event of readSnapshots(stream)) {} };
  await expect(receive()).rejects.toThrow();
});
