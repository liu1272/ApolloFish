"""Minimal idalib helper: open the ApolloFish .i64 and expose decompile/xref helpers."""

import os
import sys

IDADIR = r"C:\kits\re\ida93\portable_win"
os.environ.setdefault("IDADIR", IDADIR)
sys.path.insert(0, os.path.join(IDADIR, "idalib", "python"))

import idapro  # noqa: E402  (must be first)

DB = (
    r"C:\kits\AISandbox\WORK\ApolloFish\ANALYSIS\ida\ApolloFish_v1.0.10_linux_amd64.i64"
)

_opened = False


def open_db(auto=False):
    global _opened
    if not _opened:
        idapro.open_database(DB, run_auto_analysis=auto)
        _opened = True
    import ida_hexrays

    try:
        ida_hexrays.init_hexrays_plugin()
    except Exception:
        pass


def close_db():
    try:
        idapro.close_database()
    except Exception:
        pass


def funcs(pattern=""):
    import idautils, ida_funcs

    out = []
    for ea in idautils.Functions():
        nm = ida_funcs.get_func_name(ea)
        if pattern in nm:
            f = ida_funcs.get_func(ea)
            out.append((ea, nm, f.end_ea - f.start_ea))
    return sorted(out, key=lambda x: x[0])


def decompile(ea):
    import ida_hexrays

    try:
        cf = ida_hexrays.decompile(ea)
        return str(cf) if cf else "<no decompile>"
    except Exception as e:
        return "<decompile error: %r>" % (e,)


def strings_in(ea):
    import ida_funcs, ida_bytes, idautils

    fn = ida_funcs.get_func(ea)
    out = []
    for head in idautils.Heads(fn.start_ea, fn.end_ea):
        for xr in idautils.XrefsFrom(head, 0):
            if xr.iscode:
                continue
            s = ida_bytes.get_strlit_contents(xr.to, -1, 0)
            if not s:
                continue
            try:
                t = s.decode("utf-8")
            except Exception:
                continue
            if 2 <= len(t) <= 300 and t not in out:
                out.append(t)
    return out


def xrefs_to_str(needle: str):
    import ida_bytes, idautils, ida_funcs, ida_idaapi

    res = []
    b = needle.encode("utf-8")
    ea = ida_bytes.find_bytes(b, 0)
    while ea != ida_idaapi.BADADDR:
        for x in idautils.XrefsTo(ea, 0):
            res.append((ea, x.frm, ida_funcs.get_func_name(x.frm)))
        ea = ida_bytes.find_bytes(b, ea + 1)
    return res


def addr_of(name):
    import ida_name, ida_idaapi

    return ida_name.get_name_ea(ida_idaapi.BADADDR, name)
