import os, re

import ida_auto, ida_funcs, ida_hexrays, ida_pro, ida_xref
import idautils

OUT = r"C:\kits\AISandbox\WORK\ApolloFish\_analysis\ida_out"
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "decomp"), exist_ok=True)
LOGP = os.path.join(OUT, "run.log")


def log(msg):
    with open(LOGP, "a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")


log("=== script start ===")
ida_auto.auto_wait()
log("=== auto analysis done ===")

funcs = [(ea, ida_funcs.get_func_name(ea)) for ea in idautils.Functions()]
with open(os.path.join(OUT, "ida_funcs.txt"), "w", encoding="utf-8") as f:
    for ea, nm in funcs:
        f.write("%016x\t%s\n" % (ea, nm))
log("funcs=%d" % len(funcs))

targets = [(ea, nm) for ea, nm in funcs if "apollofish" in nm]
log("apollofish funcs=%d" % len(targets))

ok = False
try:
    ok = ida_hexrays.init_hexrays_plugin()
except Exception as e:
    log("hexrays init error %r" % (e,))
log("hexrays init=%s" % ok)

if ok:
    for i, (ea, nm) in enumerate(targets):
        try:
            cf = ida_hexrays.decompile(ea)
            if cf is not None:
                safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", nm)[:150]
                with open(
                    os.path.join(OUT, "decomp", "%04d_%s.c" % (i, safe)),
                    "w",
                    encoding="utf-8",
                ) as f:
                    f.write("/* %s @ %016x */\n" % (nm, ea))
                    f.write(str(cf))
        except Exception as e:
            log("decomp fail %s: %r" % (nm, e))
        if i % 25 == 0:
            log("progress %d/%d" % (i, len(targets)))

# call graph among apollofish functions
name_by_ea = {ea: nm for ea, nm in funcs}
with open(os.path.join(OUT, "callgraph.txt"), "w", encoding="utf-8") as f:
    for ea, nm in targets:
        fn = ida_funcs.get_func(ea)
        if fn is None:
            continue
        callees = set()
        for head in idautils.Heads(fn.start_ea, fn.end_ea):
            for xr in idautils.XrefsFrom(head, 0):
                if xr.type in (ida_xref.fl_CN, ida_xref.fl_CF):
                    t = name_by_ea.get(xr.to)
                    if t and "apollofish" in t:
                        callees.add(t)
        if callees:
            f.write("%s -> %s\n" % (nm, ", ".join(sorted(callees))))
log("=== done ===")
ida_pro.qexit(0)
