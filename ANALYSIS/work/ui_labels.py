import glob
import os


def has_cjk(s: str) -> bool:
    return any(0x4E00 <= ord(c) <= 0x9FFF for c in s)


def labels(fn: str):
    s = open(fn, encoding="utf-8", errors="replace").read()
    out = []
    parts = s.split('"')
    # 偶数下标是字符串内容
    for i in range(1, len(parts), 2):
        t = parts[i]
        if 2 <= len(t) <= 22 and has_cjk(t) and "\\" not in t and t not in out:
            out.append(t)
    return out


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    fe = os.path.join(base, "frontend")
    pats = [
        "assets_fishmail_add*.js",
        "assets_fishweb*.js",
        "assets_templateweb_add*.js",
        "assets_report*.js",
        "assets_study_add*.js",
        "assets_system*.js",
        "assets_mail_config*.js",
        "assets_fishweb_info*.js",
        "assets_fishmail_info*.js",
        "assets_login*.js",
        "assets_home*.js",
    ]
    for p in pats:
        for fn in sorted(glob.glob(os.path.join(fe, p))):
            ls = labels(fn)
            print("==", os.path.basename(fn), len(ls))
            print("   " + " | ".join(ls[:90]))
