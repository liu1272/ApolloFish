"""Length-neutral patch of the embedded home chunk inside the ApolloFish binaries.

What it does (no source needed, embedded asset bytes only):
  dist/assets/home-*.js polls, every 30s:
     GET <panel>/api/fishclick/search?fishclick_type=web      <-- NO page/limit => returns EVERY row
  The backend (internal/api.FishClickSearch) only applies LIMIT when the
  `limit` query param is present, so the dashboard downloads the whole
  fishclick table (tens of MB) on every poll.

  Patch: add `,limit:2e3` (newest 2000 web clicks) to that one axios call and
  win the bytes back by shrinking one unused echarts `console.warn("Not implemented.")`
  statement, so the embedded file keeps its exact byte length (embed.FS
  records the size, so the length MUST NOT change).
"""

import hashlib
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HOME_CHUNK = os.path.join(BASE, "frontend", "assets_home-Bu1Ad_Cg.js")

OLD_PARAMS = b'params:{fishclick_type:"web"}'
NEW_PARAMS = b'params:{fishclick_type:"web",limit:2e3}'
OLD_WARN = b'console.warn("Not implemented.")'
NEW_WARN = b"0" + b" " * (len(OLD_WARN) - 1 - (len(NEW_PARAMS) - len(OLD_PARAMS)))

assert len(NEW_WARN) == len(OLD_WARN) - (len(NEW_PARAMS) - len(OLD_PARAMS)), (
    "byte budget mismatch"
)


def patch_chunk(raw: bytes) -> bytes:
    assert raw.count(OLD_PARAMS) == 1, "params site not unique: %d" % raw.count(
        OLD_PARAMS
    )
    assert raw.count(OLD_WARN) >= 1, "warn site missing"
    out = raw.replace(OLD_PARAMS, NEW_PARAMS, 1)
    # shrink the FIRST occurrence only (echarts radar convertToPixel - never used by the dashboard)
    idx = out.find(OLD_WARN)
    out = out[:idx] + NEW_WARN + out[idx + len(OLD_WARN) :]
    assert len(out) == len(raw), "length changed: %d -> %d" % (len(raw), len(out))
    return out


def patch_binary(bin_path: str, raw_orig: bytes, raw_new: bytes) -> str:
    data = bytearray(open(bin_path, "rb").read())
    off = data.find(raw_orig[:64])
    if off < 0:
        raise SystemExit("home chunk not found in %s" % bin_path)
    if bytes(data[off : off + len(raw_orig)]) != raw_orig:
        raise SystemExit("home chunk region mismatch in %s" % bin_path)
    data[off : off + len(raw_new)] = raw_new
    out_path = bin_path + ".patched"
    open(out_path, "wb").write(bytes(data))
    return out_path, off


def main():
    raw = open(HOME_CHUNK, "rb").read()
    new = patch_chunk(raw)
    print(
        "chunk  %d -> %d bytes (identical length: %s)"
        % (len(raw), len(new), len(raw) == len(new))
    )
    print("params: %s" % NEW_PARAMS.decode())
    print("warn  : %r" % NEW_WARN)

    root = os.path.dirname(os.path.dirname(BASE))  # ANALYSIS/work -> project root
    bins = [
        os.path.join(root, "ApolloFish_v1.0.10_linux_amd64"),
        os.path.join(root, "ApolloFish_v1.0.10_windows_amd64.exe"),
    ]
    for b in bins:
        if not os.path.exists(b):
            print("skip missing", b)
            continue
        out, off = patch_binary(b, raw, new)
        print(
            "patched %s @0x%x -> %s (%d bytes)"
            % (os.path.basename(b), off, os.path.basename(out), os.path.getsize(out))
        )


if __name__ == "__main__":
    main()
