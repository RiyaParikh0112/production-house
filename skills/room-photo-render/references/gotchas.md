# Problems already met (and fixes)

- **Codex `-i` / `--image` takes several files.** A prompt placed after it is read as a second image, and Codex exits with "No prompt provided via stdin." Use `--image=<file>` and pass the prompt on stdin with `-` (the script does this).
- **Codex needs its own config folder (`~/.codex`) and network.** From a sandboxed shell, run it with the sandbox off. Use `-s workspace-write -C <out dir>` so it can only write the output folder.
- **Where the file lands:** ask Codex to save the image under an exact file name in the current directory. It does; `-o last.txt` holds its last message.
- **Live path tracing in the browser (three-gpu-pathtracer 0.0.23 + three r160) failed:** the BVH hit max depth on code-made geometry, and the GPU reset ("Context Lost") after about 11 s, even on an Apple M5. Pre-rendered photos are the reliable way to get real light on phones.
- **After repeated GPU resets, Chromium blocks WebGL for that origin** ("Web page caused context loss and was blocked"). Load the page from another origin (`127.0.0.1` instead of `localhost`) or restart the browser.
- **Artifact hosts may refuse `.glb`.** Convert a GLB to a self-contained `.gltf.json` (base64 buffer in `buffers[0].uri`); GLTFLoader reads it unchanged. Avoid meshopt compression where WebAssembly may be blocked; use plain quantization.
- **zsh does not word-split** `$OPTS`; use `${=OPTS}`.
- **Poly Haven API** rejects Python's default user agent (403) and truncates long reads through some proxies; use `curl -A "<name>" --retry 5`.
