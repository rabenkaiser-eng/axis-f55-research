"""M4 build: per-symbol full C/post-C feature+OHLC caches and 1-in-4 C sample with 12 exits."""
import os, sys, time
import numpy as np
import idxm4_common as C


def build_sym(sym):
    w = C.WORK
    t0 = time.time()
    dfc = C.load_csv_c(sym)
    if dfc is None:
        print(sym, "no C data"); return
    fc = C.compute_features(dfc)
    np.savez(os.path.join(w, "fullC_%s.npz" % sym),
             t=fc["t"], o=fc["o"], h=fc["h"], l=fc["l"], c=fc["c"], atr=fc["atr"], F=fc["F"])
    n = len(fc["c"])
    idx = np.arange(260, n - 289, 4, dtype=np.int64)
    idx = idx[fc["warm"][idx]]
    Ns = len(idx)
    R = np.empty((len(C.EXITS), Ns), dtype=np.float32)
    for ei, ex in enumerate(C.EXITS):
        R[ei] = C.simulate_exit(idx, fc["o"], fc["h"], fc["l"], fc["c"], fc["atr"], ex)
    years = ((fc["t"][idx] // 86400) + 3) % 7  # placeholder replaced below
    # calendar year from unix time (UTC)
    years = np.array([int(time.strftime("%Y", time.gmtime(int(x)))) for x in fc["t"][idx]], dtype=np.int16)
    np.savez(os.path.join(w, "sampC_%s.npz" % sym),
             idx=idx, F=fc["F"][idx], R=R, t=fc["t"][idx], year=years)
    t1 = time.time()
    dfp = C.load_csv_post(sym)
    if dfp is not None and len(dfp):
        fp = C.compute_features(dfp)
        np.savez(os.path.join(w, "fullP_%s.npz" % sym),
                 t=fp["t"], o=fp["o"], h=fp["h"], l=fp["l"], c=fp["c"], atr=fp["atr"], F=fp["F"])
        n2 = len(fp["c"])
    else:
        n2 = 0
    print("%s C n=%d samp=%d post n=%d  %.1fs (post %.1fs)" % (
        sym, n, Ns, n2, time.time() - t0, time.time() - t1), flush=True)


if __name__ == "__main__":
    syms = sys.argv[1:] if len(sys.argv) > 1 else C.SYMS
    for s in syms:
        build_sym(s)
