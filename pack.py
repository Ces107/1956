"""A study: the plans of every village of one French department in the format T3 (the shape is told in pueblos-america/tools/pack.py).
   python pack.py 12     reads in/bdtopo.gpkg (IGN, BD TOPO), in/bat.json.gz (cadastre, Etalab), in/ban.csv.gz, in/communes.json; writes pack/<dep>/fr-<insee>[-<n>].bin and stats.json"""
import sys, json, gzip, math, re, csv, collections, zlib, statistics, unicodedata, time; from pathlib import Path
import numpy as np, shapely, pyogrio, pyproj
DEP = sys.argv[1]; KY = 110574.; NMAX = 9500; RMAX = 1250.; OUT = Path('pack') / DEP; OUT.mkdir(parents=True, exist_ok=True); G = 'in/bdtopo.gpkg'; t0 = time.time(); S = {'department': DEP}
say = lambda *a: print('%5.0f s' % (time.time() - t0), *a, flush=True); lay = [r[0] for r in pyogrio.list_layers(G)]; TO = pyproj.Transformer.from_crs(2154, 4326, always_xy=True); BACK = pyproj.Transformer.from_crs(4326, 2154, always_xy=True)
def layer(n, want):
    f = pyogrio.read_info(G, layer=n)['fields']; miss = [w for w in want if w not in f]
    if miss: say(n, 'without', miss, 'it has', list(f))
    m, _, g, v = pyogrio.raw.read(G, layer=n, columns=[w for w in want if w in f]); d = dict(zip(m['fields'], v)); N = len(g)
    for w in miss: d[w] = np.full(N, None, object)
    d['g'] = shapely.force_2d(shapely.from_wkb(g)); return d
num = lambda v: np.nan_to_num(np.array(v, float), nan=0.)
txt = lambda v: np.array([('' if s is None or s != s else str(s)) for s in v], object)

# ---------- the buildings
B = layer('batiment', ['cleabs', 'nature', 'usage_1', 'usage_2', 'construction_legere', 'etat_de_l_objet', 'nombre_de_logements', 'nombre_d_etages', 'hauteur', 'date_d_apparition', 'identifiants_rnb'])
n0 = len(B['g']); say(n0, 'buildings of the BD TOPO'); A = shapely.area(B['g']); light = np.array([bool(v) and v == v for v in B['construction_legere']]); live = txt(B['etat_de_l_objet']); S['states'] = collections.Counter(live.tolist()).most_common(6)
keep = (A >= 20) & ~light & np.isin(live, ['En service', '']); C = {k: v[keep] for k, v in B.items()}; A = A[keep]; c = shapely.get_coordinates(shapely.point_on_surface(C['g'])); n = len(A)
u1, u2, nat = txt(C['usage_1']), txt(C['usage_2']), txt(C['nature']); H = num(C['hauteur']); lg = num(C['nombre_de_logements']); et = num(C['nombre_d_etages'])
S['buildings'] = dict(all=n0, light=int(light.sum()), kept=n, height=round(float((H > 0).mean()), 3), floors=round(float((et > 0).mean()), 3), dwellings=round(float((lg > 0).mean()), 3), date=round(float(np.mean([v is not None and v == v and str(v) != 'NaT' for v in C['date_d_apparition']])), 3), rnb=round(float(np.mean([bool(v) for v in txt(C['identifiants_rnb'])])), 3), usage=collections.Counter(u1.tolist()).most_common(9), nature=collections.Counter(nat.tolist()).most_common(14))
tree = shapely.STRtree(C['g'])
# an address whose nearest building (30 m) has no known use makes that building one that can be lit
P = []; streets_ban = set()
for r in csv.DictReader(gzip.open('in/ban.csv.gz', 'rt', encoding='utf8'), delimiter=';'):
    try: P.append((float(r['x']), float(r['y'])))
    except ValueError: continue
    streets_ban.add((r['code_insee'], r['nom_voie']))
P = np.array(P); q, near = tree.query_nearest(shapely.points(P), max_distance=30., all_matches=False); door = np.zeros(n, bool); door[near] = True
res = (lg > 0) | (u1 == 'Résidentiel') | (u2 == 'Résidentiel'); extra = ~res & door & np.isin(u1, ['Indifférencié', '']); can = res | extra; S['homes'] = dict(residential=int(res.sum()), unknown_with_address=int(extra.sum()), dwellings=int(lg.sum()), addresses=len(P), street_names=len(streets_ban)); say(S['homes'])

# ---------- against the cadastre
K = json.load(gzip.open('in/bat.json.gz')); f = K['features']; kg = shapely.from_geojson([json.dumps(x['geometry']) for x in f]); kt = np.array([x['properties'].get('type') for x in f]); km = shapely.transform(kg, lambda a: np.stack(BACK.transform(a[:, 0], a[:, 1]), 1)); ka = shapely.area(km); kp = shapely.point_on_surface(km); hard = (kt == '01') & (ka >= 20)
hit = np.zeros(len(f), bool); hit[tree.query(kp, 'intersects')[0]] = True; S['cadastre'] = dict(all=len(f), types=collections.Counter(kt.tolist()).most_common(4), hard20=int(hard.sum()), hard20_also_in_bdtopo=round(float(hit[hard].mean()), 4), fields=list(f[0]['properties'])); say(S['cadastre']); del K, f, kg, km, kp

# ---------- communes, hamlets, streets, water, names
M = layer('commune', ['code_insee', 'nom_officiel', 'population']); J = {j['code']: j for j in json.load(open('in/communes.json', encoding='utf8'))}
Z = layer('zone_d_habitation', ['nature', 'toponyme', 'importance', 'etat_de_l_objet']); S['habitation'] = collections.Counter(txt(Z['nature']).tolist()).most_common(12)
Rr = layer('troncon_de_route', ['nature', 'importance', 'nom_voie_ban_gauche', 'nom_voie_ban_droite', 'nom_collaboratif_gauche', 'cpx_toponyme_route_nommee', 'position_par_rapport_au_sol']); S['roads'] = collections.Counter(txt(Rr['nature']).tolist()).most_common(14)
rn = np.array([a or b or d for a, b, d in zip(txt(Rr['nom_voie_ban_gauche']), txt(Rr['nom_voie_ban_droite']), txt(Rr['nom_collaboratif_gauche']))], object); S['road_with_name'] = round(float(np.mean([bool(v) for v in rn])), 3); rt = shapely.STRtree(Rr['g'])
Wp = layer('surface_hydrographique', ['nature']); Wl = layer('troncon_hydrographique', ['nature', 'cpx_toponyme_de_cours_d_eau', 'classe_de_largeur', 'persistance', 'position_par_rapport_au_sol']); wpt, wlt = shapely.STRtree(Wp['g']), shapely.STRtree(Wl['g'])
I = layer('zone_d_activite_ou_d_interet', ['categorie', 'nature', 'toponyme', 'importance']); S['interest'] = collections.Counter(txt(I['nature']).tolist()).most_common(40); it = shapely.STRtree(I['g']); say('layers read')
KIND = {'Eglise': 'c', 'Église': 'c', 'Chapelle': 'c', 'Cathédrale': 'c', 'Abbaye': 'c', 'Culte catholique ou orthodoxe': 'c', 'Culte protestant': 'c', 'Culte chrétien': 'c', 'Mairie': 'a', 'Enseignement primaire': 's', 'Collège': 's', 'Lycée': 's', 'Enseignement secondaire': 's', 'Hôpital': 'h', 'Château': 'm', 'Marché': 'm', 'Musée': 'm', 'Cimetière': 'k', 'Parc': 'p', 'Place': 'p'}
varint_n = 0
def varint(a):
    a = np.asarray(a, np.uint64); m = np.ones(len(a), np.int64)
    for k in (7, 14, 21, 28): m += a >= (1 << k)
    o = np.zeros(int(m.sum()), np.uint8); p = np.concatenate([[0], m.cumsum()[:-1]]).astype(np.int64)
    for k in range(5):
        w = m > k; o[p[w] + k] = ((a[w] >> np.uint64(7 * k)) & np.uint64(127)).astype(np.uint8) | np.where(m[w] > k + 1, 128, 0).astype(np.uint8)
    return o.tobytes()
zig = lambda a: np.where(a >= 0, a * 2, -a * 2 - 1)
def outline(g):
    P = []
    for q in shapely.get_parts(g):
        L = []
        for i in range(-1, shapely.get_num_interior_rings(q)):
            r = shapely.get_exterior_ring(q) if i < 0 else shapely.get_interior_ring(q, i)
            if i >= 0 and shapely.area(shapely.polygons(r)) < 8: continue
            c = np.rint(shapely.get_coordinates(shapely.simplify(r, .25)) * 5).astype(np.int64); c = c[np.r_[True, (np.diff(c, axis=0) != 0).any(1)]]
            if len(c) < 4:
                if i < 0: break
                continue
            L.append(c)
        if L: P.append(L)
    return P
def joined(L, circle, eps, least):
    D = collections.defaultdict(list)
    for nm, w, g in L: D[nm, w].append(g)
    out = []
    for (nm, w), v in sorted(D.items()):
        g = shapely.line_merge(shapely.multilinestrings([q for q in shapely.get_parts(shapely.intersection(shapely.union_all(np.array(v, object)), circle)) for q in shapely.get_parts(q) if q.geom_type == 'LineString'] or [shapely.linestrings([[0, 0], [0, 0]])]))
        for q in shapely.get_parts(shapely.simplify(g, eps)):
            if q.length < (1 if nm else least): continue
            c = np.rint(shapely.get_coordinates(q)).astype(int); out.append((q.length, nm, w, c.ravel().tolist()))
    return [[nm, w, c] for _, nm, w, c in sorted(out, key=lambda a: (-a[0], a[1]))]
WAY = {'Type autoroutier': 7, 'Route à 2 chaussées': 7, 'Route à 1 chaussée': 5, 'Rond-point': 5, 'Bretelle': 5, 'Route empierrée': 2, 'Chemin': 2, 'Sentier': 2, 'Escalier': 2}
def write(path, pid, name, cx, cy, r, sel, more=True):
    lon, lat = TO.transform(cx, cy); lon, lat = round(lon, 6), round(lat, 6); k = 111320 * math.cos(math.radians(lat))
    def m(g): return shapely.transform(g, lambda a: (np.stack(TO.transform(a[:, 0], a[:, 1]), 1) - [lon, lat]) * [k, KY])
    g = m(C['g'][sel]); P = [outline(x) for x in g]; ok = [i for i, p in enumerate(P) if p]; sel = sel[ok]; g = g[ok]; P = [P[i] for i in ok]
    if not P: return 0, sel
    q = np.array([p[0][0][0] for p in P]); s = ((q + 65000) // 150).clip(0, 1023); z = np.zeros(len(P), np.int64)
    for b in range(10): z |= ((s[:, 0] >> b) & 1) << (2 * b) | ((s[:, 1] >> b) & 1) << (2 * b + 1)
    o = np.lexsort((q[:, 1], q[:, 0], z)); P = [P[i] for i in o]; sel = sel[o]; g = g[o]; rings = []; Q = []
    for polys in P:
        rings.append(len(polys))
        for L in polys: rings.append(len(L)); rings += [len(x) for x in L]; Q += L
    D = np.diff(np.concatenate(Q), axis=0, prepend=[[0, 0]]); N = len(P); head = dict(id=pid, name=name, lat=lat, lon=lon, r=int(round(r)), n=N)
    fl = np.where(H[sel] > 0, np.maximum(1, np.rint(H[sel] / 3.)), 1).clip(1, 60).astype(int); ref = [str(v)[8:].lstrip('0') for v in C['cleabs'][sel]]
    if more:
        circle = shapely.buffer(shapely.points(cx, cy), r); i = rt.query(circle, 'intersects'); i = [v for v in i if (nn := str(Rr['nature'][v])) in WAY]
        rg = m(Rr['g'][i]) if len(i) else []; cl = shapely.buffer(shapely.points(0, 0), r, quad_segs=12)
        head['streets'] = joined([(rn[v] if len(rn[v]) <= 40 else '', WAY[str(Rr['nature'][v])], x) for v, x in zip(i, rg)], cl, 1.2, 40)
        W = [x for x in m(Wp['g'][wpt.query(circle, 'intersects')])]; i = [v for v in wlt.query(circle, 'intersects') if str(Wl['persistance'][v]) == 'Permanent']; W += [shapely.buffer(shapely.simplify(x, 1.5), 1.8, quad_segs=1, cap_style='flat', join_style='mitre', mitre_limit=2.) for x in (m(Wl['g'][i]) if len(i) else [])]
        head['water'] = [['', np.rint(shapely.get_coordinates(shapely.get_exterior_ring(q))).astype(int).ravel().tolist()] for q in sorted((q for q in shapely.get_parts(shapely.simplify(shapely.intersection(shapely.union_all(np.array([shapely.make_valid(x) for x in W], object), grid_size=.05), cl), 1.5)) if q.geom_type == 'Polygon' and q.area > 250), key=lambda q: -q.area)] if W else []
        mon = {}; marks = []; tr = shapely.STRtree(g); seen = set()
        for v in it.query(circle, 'intersects'):
            kd = KIND.get(str(I['nature'][v])); nm = txt(I['toponyme'][v:v + 1])[0]
            if not kd or not nm and kd != 'a' or (kd, nm) in seen: continue
            nm = nm or 'Mairie'; nm = nm[0].upper() + nm[1:]; seen.add((kd, nm)); x = m(shapely.point_on_surface(I['g'][v])); j = tr.query(x, 'dwithin', 12.) if kd in 'csahm' else []
            j = sorted((w for w in j if str(w) not in mon and shapely.area(g[w]) > 60), key=lambda w: shapely.distance(g[w], x))
            if len(j): mon[str(j[0])] = [nm, 0, 0, kd]
            else: marks.append([kd, nm, round(x.x), round(x.y)])
        head['mon'], head['marks'] = mon, marks
    whole = json.dumps({**head, 'refs': ' '.join(ref)}, ensure_ascii=False, separators=(',', ':')).encode(); one = np.zeros(N, int)
    raw = b''.join((b'T3', len(whole).to_bytes(4, 'little'), whole, varint(one), varint(one), varint(np.where(can[sel], np.maximum(1, lg[sel]), 0).clip(0, 4000).astype(int)), varint(fl * 2 + (H[sel] <= 0)), varint(one), varint(rings), varint(zig(D[:, 0])), varint(zig(D[:, 1]))))
    b = zlib.compressobj(9, zlib.DEFLATED, 31, 9); b = b.compress(raw) + b.flush()
    if path: path.write_bytes(b)
    return len(b), sel
def clusters(x, y, cell=45., link=2):
    kx, ky = np.floor(x / cell).astype(int), np.floor(y / cell).astype(int); D = collections.defaultdict(list); lab = np.full(len(x), -1)
    for i, k in enumerate(zip(kx.tolist(), ky.tolist())): D[k].append(i)
    n = 0
    for k in list(D):
        if lab[D[k][0]] >= 0: continue
        st = [k]; lab[D[k]] = n
        while st:
            a, b = st.pop()
            for i in range(-link, link + 1):
                for j in range(-link, link + 1):
                    w = (a + i, b + j)
                    if i * i + j * j <= link * link + 1 and w in D and lab[D[w][0]] < 0: lab[D[w]] = n; st.append(w)
        n += 1
    return lab
# ---------- one commune after another
zt = shapely.STRtree(Z['g']); zn = txt(Z['toponyme']); zk = txt(Z['nature']); rows = []; ct = shapely.STRtree(shapely.points(c)); inside = np.zeros(n, bool); hist = {}
for k in np.argsort(txt(M['code_insee'])):
    code = str(M['code_insee'][k])
    if not code.startswith(DEP): continue
    j = J.get(code, {}); name = j.get('nom') or str(M['nom_officiel'][k]); s = np.sort(ct.query(M['g'][k], 'intersects')); 
    if len(s) == 0: rows.append(dict(id=code, name=name, n=0)); continue
    x, y = c[s, 0], c[s, 1]; hm = can[s]; p = (j.get('mairie') or j.get('centre') or {}).get('coordinates'); px, py = BACK.transform(*p) if p else (float(np.median(x)), float(np.median(y))); lab = clusters(x, y); d = np.hypot(x - px, y - py); own = lab[d.argmin()]
    big = np.bincount(lab); 
    if big[own] < 12: w = np.array([(lab == v).sum() * math.exp(-float(d[lab == v].min()) / 700.) for v in range(len(big))]); own = int(w.argmax()) if w.max() > 3 * big[own] else own
    m = lab == own; X, Y = x[m], y[m]; cx, cy = [(np.quantile(v, .015) + np.quantile(v, .985)) / 2 for v in (X, Y)]; r = float(np.quantile(np.hypot(X - cx, Y - cy), .985)) + 45
    if r > RMAX or m.sum() / (math.pi * r * r / 1e4) < 3 and r > 450:   # a city, or a string of hamlets: around the town hall, where the houses are thickest
        ax, ay = px, py
        for w in (500., 400., 400., 300.): g = np.exp(-((x - ax) ** 2 + (y - ay) ** 2) / w ** 2); ax, ay = float((x * g).sum() / g.sum()), float((y * g).sum() / g.sum())
        cx, cy = ax, ay; r = RMAX if m.sum() > 2500 or r > RMAX else max(420., float(np.quantile(np.hypot(X - cx, Y - cy), .6)))
    d = np.hypot(x - cx, y - cy)
    if (d <= r).sum() < 45: r = max(200., min(700., float(np.sort(d)[min(44, len(d) - 1)]) + 25))
    if (d <= r).sum() > NMAX: r = float(np.sort(d)[NMAX - 1])
    size, sel = write(OUT / f'fr-{code}.bin', 'fr-' + code, name, cx, cy, max(200., r), s[d <= r]); inside[sel] = True; row = dict(id=code, name=name, pop=j.get('population'), of=len(s), homes_of=int(hm.sum()), n=len(sel), homes=int(can[sel].sum()), r=round(r), bytes=size, hamlets=[]); used = [(cx, cy, r)]
    H0 = []
    for v in zt.query(M['g'][k], 'intersects'):
        if not zn[v] or 'habit' not in zk[v].lower() and zk[v] not in ('Quartier', 'Hameau'): continue
        q = shapely.point_on_surface(Z['g'][v]); d = np.hypot(x - q.x, y - q.y)
        if d.min() > 250: continue
        near = lab == lab[d.argmin()]; near = near if near.sum() < 400 else d < 300; H0.append((int((near & hm).sum()), zn[v], near, q))
    i = 0
    for hh, nm, near, q in sorted(H0, key=lambda a: (-a[0], a[1])):
        near = near & (np.hypot(x - q.x, y - q.y) < 450); left = near & ~inside[s]
        if (left & hm).sum() < 5 or near.sum() < 6: continue
        cx, cy = float(x[near].min() + x[near].max()) / 2, float(y[near].min() + y[near].max()) / 2; r = max(120., min(420., float(np.hypot(x[near] - cx, y[near] - cy).max()) + 35)); d = np.hypot(x - cx, y - cy); i += 1
        nm = nm[0].upper() + nm[1:]; z, sel = write(OUT / f'fr-{code}-{i}.bin', f'fr-{code}-{i}', nm, cx, cy, r, s[d <= r]); inside[sel] = True; row['hamlets'].append([i, nm, len(sel), int(can[sel].sum()), z])
    row['covered'] = round(float(inside[s][hm].mean()), 3) if hm.any() else 1; z, _ = write(None, 'x', name, float(np.median(x)), float(np.median(y)), 9000., s, more=False); row['whole_bytes'] = z; rows.append(row)
    if len(rows) % 40 == 0: say(len(rows), 'communes')
R = [r for r in rows if r.get('bytes')]; md = lambda f: [round(statistics.mean(map(f, R))), round(statistics.median(map(f, R)))]
S['result'] = dict(communes=len(R), files=len(R) + sum(len(r['hamlets']) for r in R), hamlets=sum(len(r['hamlets']) for r in R), MB=round(sum(r['bytes'] + sum(h[4] for h in r['hamlets']) for r in R) / 1e6, 2), homes_all=int(can.sum()), homes_in_a_file=round(float(inside[can].mean()), 4), main_bytes_mean_median=md(lambda r: r['bytes']), buildings_mean_median=md(lambda r: r['of']), whole_commune_MB=round(sum(r['whole_bytes'] for r in R) / 1e6, 2), whole_bytes_mean_median=md(lambda r: r['whole_bytes']), worst_covered=sorted((r['covered'], r['name']) for r in R)[:12], biggest=sorted(((r['bytes'], r['name'], r['n']) for r in R), reverse=True)[:5])
json.dump(dict(S, rows=rows), open('stats.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0, default=str); say(json.dumps({k: v for k, v in S.items()}, ensure_ascii=False, default=str, indent=1))
