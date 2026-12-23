"""The narrator's voice on a server without PyTorch: Kokoro-82M through onnxruntime, with the exact moment of every word.
speak(text, voice, speed) -> (samples at 24 kHz, [[word, start, end]...])
The words become sounds with misaki, the same way as in Kokoro itself, so Michael sounds the same as on a PC.
The published ONNX file hides how long each sound lasts; that number is inside the graph, so it is added as an extra output.
KOKORO_DIR holds kokoro-v1.0.onnx and voices-v1.0.bin (release model-files-v1.0 of thewh1teagle/kokoro-onnx, downloaded while running)."""
import os, re
import numpy as np
D = os.environ.get("KOKORO_DIR", "out/kokoro"); norm = lambda s: re.sub(r"[^\w]", "", s.lower()); _k = None
def graph():
    """a copy of the model that also reports the length of every sound"""
    import onnx
    a, b = os.path.join(D, "kokoro-v1.0.onnx"), os.path.join(D, "kokoro-timed.onnx")
    if os.path.exists(b): return b
    m = onnx.load(a)
    if not any(o.name == "duration" for o in m.graph.output):
        near = [n for n in m.graph.node if n.op_type == "Round"]; assert len(near) == 1, [n.name for n in near]  # duration = round(sum(sigmoid) / speed), at least 1
        m.graph.node.append(onnx.helper.make_node("Cast", [near[0].output[0]], ["duration"], to=onnx.TensorProto.INT64)); m.graph.output.append(onnx.helper.make_tensor_value_info("duration", onnx.TensorProto.INT64, None))
    onnx.save(m, b); return b
def load():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro; from misaki import en, espeak
        k = Kokoro(graph(), os.path.join(D, "voices-v1.0.bin")); _k = (k, en.G2P(trf=False, british=False, fallback=espeak.EspeakFallback(british=False), unk=""))
    return _k
def speak(text, voice="am_michael", speed=1.1):
    k, g2p = load(); _, T = g2p(text)
    for t in T: t.phonemes = t.phonemes or ""
    ps = "".join(t.phonemes + (" " if t.whitespace else "") for t in T).strip(); assert len(ps) <= 510, f"chapter too long to say in one go: {len(ps)} sounds"
    names = [i.name for i in k.sess.get_inputs()]; ids = [k.tokenizer.vocab[c] for c in ps if c in k.tokenizer.vocab]; assert len(ids) == len(ps), "sound outside the vocabulary"
    typ = {i.name: np.int64 if "int64" in i.type else np.int32 if "int32" in i.type else np.float32 for i in k.sess.get_inputs()}; tok = "input_ids" if "input_ids" in names else "tokens"; assert typ["speed"] is np.float32, "this model only takes whole speeds"
    out = [o.name for o in k.sess.get_outputs()]; r = dict(zip(out, k.sess.run(None, {tok: np.array([[0, *ids, 0]], typ[tok]), "style": np.asarray(k.voices[voice][len(ps) - 1], np.float32).reshape(1, 256), "speed": np.array([speed], np.float32)})))
    x = np.asarray(r[out[0]], np.float32).ravel(); dur = np.maximum(1, np.asarray(r["duration"]).ravel()).astype(int); assert abs(dur.sum() * 600 - len(x)) <= 1200, (int(dur.sum()) * 600, len(x))
    # the same sums as KPipeline.join_timestamps
    left = right = 2 * max(0, int(dur[0]) - 3); i = 1; words = []
    for t in T:
        if i >= len(dur) - 1: break
        if not t.phonemes:
            if t.whitespace: i += 1; left = right + dur[i]; right = left + dur[i]; i += 1
            continue
        j = i + len(t.phonemes)
        if j >= len(dur): break
        a = left / 80; sp = int(dur[j]) if t.whitespace else 0; left = right + 2 * int(dur[i:j].sum()) + sp
        if norm(t.text): words.append([norm(t.text), float(a), float(left / 80)])
        right = left + sp; i = j + (1 if t.whitespace else 0)
    return x, words
