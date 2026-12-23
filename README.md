# Keel Playground

Standalone self hosted WebAssembly browser Playground for Keel 1.0.0.

## Architecture

`compiler/` is a Keel package that imports the compiler package and emits JSON requests. `web/keel_compiler.js` loads the compiler WASM, while `web/keel_wasm_host.mjs` provides the ABI v2 WASI host used by the browser worker and Node parity checks. The remaining files in `web/` are the static editor and example UI.

## Local development

Run a static server from the repository root:

```sh
python3 -m http.server 8000 -d web
```

Open `http://localhost:8000`.

## Building the compiler WASM

`scripts/build_wasm.py` runs Keel with `--target wasm32-wasip1 --emit-llvm`, links the generated LLVM IR with the native runtime using `wasi-sdk` clang, rejects absolute `.keel` paths, and syncs the WASI host module. Set `WASI_SDK_PATH` when the SDK is not in the local cache.

```sh
WASI_SDK_PATH=/path/to/wasi-sdk ./build.sh
```

## Tests

```sh
keel check --project compiler
python3 scripts/test_playground.py
```

The test suite runs all published examples plus REPL, phase dump, arguments, streams, UTF-8, path leak, and runtime host parity checks in Node.js.

## GitHub Pages consumption

`keellang.github.io` can download `keel-playground-<version>-web.tar.gz` from a tagged release, verify it with `SHA256SUMS.txt`, and publish the extracted `web/` bundle as the Playground site.

## License

MIT + NO CLAUDE License (MITNC-1.0, `LicenseRef-MITNC-1.0`) — see [LICENSE](LICENSE).
