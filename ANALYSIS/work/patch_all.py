"""ApolloFish v1.0.10 binary patcher (reproducible).

Patches
-------
A. frontend (always)
   The embedded dist/assets/home-*.js polls every 30s:
       GET <panel>/api/fishclick/search?fishclick_type=web
   internal/api.FishClickSearch only calls Limit() when the `limit` query
   param is present, so the dashboard downloads the WHOLE fishclick table
   (40k rows / ~34 MB) on every poll.  We append `,limit:2e3`.
   go:embed indexes files by exact byte length, so the edit must be
   length-neutral: the 11 bytes are won back by shrinking one unused
   echarts `console.warn("Not implemented.")` in the same file.

B. nolicense (--nolicense)
   internal/licensing.Active() is the single gate used by
   licensing.Middleware.func1 (403 authorization_required) and by
   fishmailsrv.runWorker.  Patch its entry to `return true`
   (mov al,1; ret).  LOGIN AUTH IS NOT TOUCHED.

Usage
-----
    python patch_all.py                      # frontend only  -> *_fixed
    python patch_all.py --nolicense          # + skip license  -> *_fixed
    python patch_all.py --nolicense --suffix _mybuild
"""

import argparse
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(BASE))
HOME_CHUNK = os.path.join(BASE, "frontend", "assets_home-Bu1Ad_Cg.js")

OLD_PARAMS = b'params:{fishclick_type:"web"}'
NEW_PARAMS = b'params:{fishclick_type:"web",limit:2e3}'
OLD_WARN = b'console.warn("Not implemented.")'

# lea r12,[rsp-0x110] / cmp r12,[r14+0x10] / jbe / push rbp / mov rbp,rsp
# sub rsp,0x188 / mov rcx,[global pool]
ACTIVE_RE = re.compile(
    rb"\x4c\x8d\xa4\x24\xf0\xfe\xff\xff"
    rb"\x4d\x3b\x66\x10"
    rb"\x0f\x86.{4}"
    rb"\x55\x48\x89\xe5"
    rb"\x48\x81\xec\x88\x01\x00\x00"
    rb"\x48\x8b\x0d",
    re.S,
)
ACTIVE_STUB = b"\xb0\x01\xc3"  # mov al,1 ; ret


def patch_frontend_chunk(raw: bytes) -> bytes:
    assert raw.count(OLD_PARAMS) == 1, "params site not unique: %d" % raw.count(
        OLD_PARAMS
    )
    assert OLD_WARN in raw, "console.warn site missing"
    free = len(NEW_PARAMS) - len(OLD_PARAMS)
    new_warn = b"0" + b" " * (len(OLD_WARN) - 1 - free)
    out = raw.replace(OLD_PARAMS, NEW_PARAMS, 1)
    i = out.find(OLD_WARN)
    out = out[:i] + new_warn + out[i + len(OLD_WARN) :]
    assert len(out) == len(raw), "chunk length changed"
    return out


def patch_nolicense(data: bytearray) -> int:
    hits = [m.start() for m in ACTIVE_RE.finditer(bytes(data))]
    if len(hits) != 1:
        raise SystemExit(
            "licensing.Active location failed (candidates: %d)" % len(hits)
        )
    off = hits[0]
    old = bytes(data[off : off + len(ACTIVE_STUB)])
    data[off : off + len(ACTIVE_STUB)] = ACTIVE_STUB
    print("   licensing.Active @0x%08x: %s -> %s" % (off, old.hex(), ACTIVE_STUB.hex()))
    return off


def out_name(name: str, suffix: str) -> str:
    base, ext = os.path.splitext(name)
    if ext.lower() == ".exe":
        return base + suffix + ext
    return name + suffix


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--nolicense", action="store_true", help="patch licensing.Active to return true"
    )
    ap.add_argument("--suffix", default="_fixed", help="output suffix (default _fixed)")
    args = ap.parse_args()

    raw = open(HOME_CHUNK, "rb").read()
    new_chunk = patch_frontend_chunk(raw)
    print(
        "[frontend] home chunk %d -> %d bytes (length kept: %s)"
        % (len(raw), len(new_chunk), len(raw) == len(new_chunk))
    )
    print("           + %s" % NEW_PARAMS.decode())

    for name in (
        "ApolloFish_v1.0.10_linux_amd64",
        "ApolloFish_v1.0.10_windows_amd64.exe",
    ):
        src = os.path.join(PROJECT, name)
        if not os.path.exists(src):
            continue
        data = bytearray(open(src, "rb").read())

        off = data.find(raw[:64])
        if off < 0 or bytes(data[off : off + len(raw)]) != raw:
            raise SystemExit("home chunk not found in " + name)
        data[off : off + len(new_chunk)] = new_chunk
        print("[%s] home chunk @0x%08x" % (name, off))

        if args.nolicense:
            patch_nolicense(data)

        dst = os.path.join(PROJECT, out_name(name, args.suffix))
        open(dst, "wb").write(bytes(data))
        print("  -> %s (%d bytes)" % (os.path.basename(dst), os.path.getsize(dst)))

    print("done")


if __name__ == "__main__":
    main()
