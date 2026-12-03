"""Independent SimPy re-implementation of the AnyLogic retrieval model.
Common random numbers: replication k uses the SAME arrivals and cycle times for every fleet size,
so the fleet size really is the only thing that changes between columns."""
import json, sys
import numpy as np, simpy
LAM, TRI, T, REPS = 8/60, (6, 9, 14), 240.0, 1000

def rep(seed, c, lam=LAM):
    r = np.random.default_rng(seed)
    gaps = r.exponential(1/lam, 400); svc = r.triangular(*TRI, 400)
    env = simpy.Environment(); fleet = simpy.Resource(env, c)
    W = []; st = dict(q=0, b=0, qa=0.0, ba=0.0, t=0.0)
    def tick():
        st['qa'] += st['q']*(env.now-st['t']); st['ba'] += st['b']*(env.now-st['t']); st['t'] = env.now
    def req(i):
        t0 = env.now; tick(); st['q'] += 1
        with fleet.request() as rq:
            yield rq
            tick(); st['q'] -= 1; st['b'] += 1
            yield env.timeout(svc[i]); tick(); st['b'] -= 1
        W.append(env.now-t0)
    n = [0]
    def src():
        for i in range(400):
            yield env.timeout(gaps[i]); n[0] += 1; env.process(req(i))
    env.process(src()); env.run(until=T); tick_end = T-st['t']
    st['qa'] += st['q']*tick_end; st['ba'] += st['b']*tick_end
    W = np.array(W)
    return dict(queue=st['qa']/T, util=st['ba']/T/c, mean=W.mean() if len(W) else np.nan,
                mx=W.max() if len(W) else np.nan, late=np.mean(W > 15) if len(W) else np.nan,
                arrived=n[0], delivered=len(W), left=n[0]-len(W))
if __name__ == '__main__':
    out = {}
    for c in (1, 2, 3):
        d = [rep(s, c) for s in range(REPS)]; out[c] = {}
        for k in d[0]:
            x = np.array([e[k] for e in d], float); x = x[~np.isnan(x)]
            out[c][k] = dict(mean=x.mean(), ci=1.96*x.std(ddof=1)/np.sqrt(len(x)), p5=np.percentile(x, 5), p95=np.percentile(x, 95))
        print(c, {k: f"{v['mean']:.2f} +-{v['ci']:.2f} [{v['p5']:.2f},{v['p95']:.2f}]" for k, v in out[c].items()})
    # sanity checks
    z = rep(7, 2, lam=1e-9+1/60*0.2); print('near-zero load mean cycle', round(z['mean'], 2), 'expected about', round(sum(TRI)/3, 2))
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
