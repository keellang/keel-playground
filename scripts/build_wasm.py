#!/usr/bin/env python3
from __future__ import annotations
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def find_wasi_sdk():
    candidates=[]
    if os.environ.get("WASI_SDK_PATH"): candidates.append(Path(os.environ["WASI_SDK_PATH"]))
    candidates += sorted(Path.home().glob(".cache/keel/wasi-sdk*"), reverse=True)
    candidates += sorted((Path(os.environ.get("USERPROFILE", ""))).glob(".cache/keel/wasi-sdk*"), reverse=True)
    candidates += sorted((ROOT.parent / "keel-lang").glob("wasi-sdk*"), reverse=True)
    for c in candidates:
        if (c/"bin/clang").is_file() and (c/"share/wasi-sysroot").is_dir(): return c
    return None
def main():
    sdk=find_wasi_sdk()
    if sdk is None: print("error: WASI SDK not found; set WASI_SDK_PATH", file=sys.stderr); return 2
    keel=os.environ.get("KEEL_BIN", "keel")
    clang=Path(os.environ.get("KEEL_CLANG", str(sdk/"bin/clang")))
    sysroot=Path(os.environ.get("WASI_SYSROOT", str(sdk/"share/wasi-sysroot")))
    env=os.environ.copy(); env["KEEL_STD_DIR"]=str(Path(os.environ.get("KEEL_STD_DIR", ROOT.parent/"keel-lang/std"))); env["KEEL_RUNTIME_DIR"]=str(Path(os.environ.get("KEEL_RUNTIME_DIR", ROOT.parent/"keel-lang/runtime/native")))
    runtime=Path(env["KEEL_RUNTIME_DIR"])
    with tempfile.TemporaryDirectory(prefix="keel-playground-") as tmp:
        ll=Path(tmp)/"playground.ll"; wasm=Path(tmp)/"keel_compiler.wasm"
        subprocess.run([keel,"--target","wasm32-wasip1","--emit-llvm",str(ll),"--project",str(ROOT/"compiler")], cwd=ROOT, env=env, timeout=600, check=True)
        rc=sorted(p for p in runtime.glob("*.c") if not p.name.startswith("test_") and p.name != "keel_cabi.c")
        subprocess.run([str(clang),"--target=wasm32-wasip1",f"--sysroot={sysroot}","-std=c11","-Os",f"-ffile-prefix-map={ROOT}=.","-Wno-override-module","-Wno-unused-command-line-argument","-Wl,--strip-all","-I",str(runtime),str(ll),*map(str,rc),"-o",str(wasm),"-lm"], cwd=ROOT, timeout=600, check=True)
        leaks=sorted(set(m.decode("ascii","replace") for m in re.findall(rb"(?:/(?:Users|home|mnt|srv|root|opt|var|tmp)/|[A-Za-z]:[/\\])[A-Za-z0-9_./\\-]+\.keel", wasm.read_bytes())))
        if leaks: raise SystemExit(f"error: WASM leaks absolute .keel paths: {leaks[0]}")
        shutil.copy2(wasm, ROOT/"web/keel_compiler.wasm")
    host=(ROOT.parent/"keel-lang/runtime/keel_wasm_host.mjs").read_text(encoding="utf-8").replace("\r\n","\n"); (ROOT/"web/keel_wasm_host.mjs").write_text(host, encoding="utf-8", newline="\n"); print("built web/keel_compiler.wasm"); return 0
if __name__ == "__main__": raise SystemExit(main())