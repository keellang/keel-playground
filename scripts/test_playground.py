#!/usr/bin/env python3
from __future__ import annotations
import json, re, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def static_checks():
    names="index.html app.js worker.js stages.js examples.js highlight.js style.css cm6.mjs favicon.svg keel_compiler.js keel_wasm_host.mjs keel_compiler.wasm".split()
    for n in names: assert (ROOT/"web"/n).is_file(), f"missing web/{n}"
    assert "js_of_ocaml" not in (ROOT/"web/keel_compiler.js").read_text(encoding="utf-8")
    leaks=re.findall(rb"(?:/(?:Users|home|mnt|srv|root|opt|var|tmp)/|[A-Za-z]:[/\\])[A-Za-z0-9_./\\-]+\.keel", (ROOT/"web/keel_compiler.wasm").read_bytes()); assert not leaks, leaks[0]
    assert (ROOT/"web/keel_wasm_host.mjs").read_text(encoding="utf-8")==(ROOT.parent/"keel-lang/runtime/keel_wasm_host.mjs").read_text(encoding="utf-8").replace("\r\n","\n"); return 4
def node_checks():
    node=shutil.which("node"); assert node, "node required"
    script=r'''
import assert from "node:assert/strict"; import fs from "node:fs"; import vm from "node:vm"; import { runKeelWasm } from "./web/keel_wasm_host.mjs"; import { EXAMPLES } from "./web/examples.js";
vm.runInThisContext(fs.readFileSync("./web/keel_compiler.js","utf8")); process.chdir("./web");
const expected={v09_syntax_tour:[".Ok(\"keel=30:total=82\")",["tour.exit"],[["stdout","Keel v0.9 ready · keel=30 · score=72 · total=82\n"]]],v03_overview:["3",[]],v09_literals_ops_control:["\"ok=true cube=343 bits=63 snap=2\"",[]],v03_tuples:["\"anchors\"",[]],v03_scoped_builders:["10",[]],v09_callable_fields_closures:["96",[]],v03_capabilities:["[1, 4, 9, 16]",[]],v09_structured_async_streams:[".Ok(\"sum=32:primary.boom+1:unsupported\")",["worker.defer","outer.defer"],[["stdout","async=32 cas=true net=unsupported\n"],["stderr","recovered=primary.boom+1\n"]]],v03_desugar:["42",["computed","computed"]],v09_opaque_constraints_unsafe:["\"[tok#7] same:tok#7 score=70 tick=1\"",[]],v03_utf8_rune:["1",[]],v03_stage4d_polish:["\"ok=true \\194\\183 Core#3\\npacket=4B\"",[]],v09_ctfe_and_pure_opt:["(89, 2420, 5)",[]],v03_e2e_five_axes:["44",["sent","cleanup","invalid packet","done"]],v04a_entrypoint:["\"no CLI args (Playground default)\"",[]]}; let count=0; assert.deepEqual(EXAMPLES.map(e=>e.id).sort(),Object.keys(expected).sort());
for(const ex of EXAMPLES){const syn=JSON.parse(KeelCompiler.exportSyntax("playground.keel",ex.code));assert.equal(syn.schema,"keel.syntax.v3");assert.ok(syn.ok&&syn.symbols.length,ex.id);const c=JSON.parse(KeelCompiler.compile("playground.keel",ex.code));assert.ok(c.ok,JSON.stringify(c));const bytes=Buffer.from(c.wasmBase64,"base64");assert.equal(bytes.length,c.wasmBytes);const out=await runKeelWasm(bytes,{captureOutput:true});const[value,trace,output=[]]=expected[ex.id];assert.deepEqual(out,{status:"ok",value,trace,output,dbg:[]},ex.id);count+=2}
const repl=(d,c)=>JSON.parse(KeelCompiler.compileRepl("repl.keel",d,c));assert.equal(repl("","").kind,"empty");const decl=repl("","fn twice(n: Int) -> Int = n * 2");assert.equal(decl.kind,"decl");const expr=repl(decl.decl,"twice(21)");assert.equal(expr.kind,"expr");assert.equal(expr.inferredType,"Int");assert.equal((await runKeelWasm(Buffer.from(expr.wasmBase64,"base64"))).value,"42");count+=4;
for(const ph of ["tokens","ast","desugar","ir","wat","llvm"]){const r=JSON.parse(KeelCompiler.dumpPhase("main.keel",ph,"fn main() -> Int = 1"));assert.ok(r.ok&&r.text.length>0,ph);count++}
const entry=JSON.parse(KeelCompiler.compile("playground.keel",EXAMPLES.find(e=>e.id==="v04a_entrypoint").code));const args=await runKeelWasm(Buffer.from(entry.wasmBase64,"base64"),{args:["--json","keel"]});assert.equal(args.value,"\"args(2): --json, keel\"");count++;
const stream=JSON.parse(KeelCompiler.compile("stream.keel",'fn main() -> Result[Unit, String] / IO { io.println("hi")?; io.eprintln("err")?; let s = io.read_stdin()?; io.println(s) }'));assert.ok(stream.ok);assert.deepEqual(await runKeelWasm(Buffer.from(stream.wasmBase64,"base64"),{stdin:"in\r\n"}),{status:"ok",value:".Ok(unit)",trace:[],output:[["stdout","hi\n"],["stderr","err\n"],["stdout","in\r\n\n"]],dbg:[]});count++;console.log(JSON.stringify({checks:count}));
'''
    r=subprocess.run([node,"--input-type=module","-e",script],cwd=ROOT,text=True,encoding="utf-8",capture_output=True,timeout=180,check=True); print(r.stdout.strip().splitlines()[-1]); return json.loads(r.stdout.strip().splitlines()[-1])["checks"]
if __name__=="__main__": print(f"playground checks passed: {static_checks()+node_checks()}")