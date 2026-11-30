// Per-frame canvas drawing. Every function here is pure in (time, geometry): no state is carried
// between frames. Things that were simulated step-by-step in the HTML version (sparks, rings,
// droplets, the comet trail, film hair and scratches) are evaluated analytically or re-derived
// from seeded random numbers, so the loop is exact and any frame can be rendered on its own.
import {
	CAREERS, E, EMB, EMBER, FLY, H, KD, L, LIFT, LIFTSC, LINKS, LNK, PAL, RGB, SIM_HZ, STARC, T, W, W1,
	clamp, computeEdge, ditherTile, edgeAt, edgeOff, grainTiles, lerp, palAt, rng, space, sprite,
} from './lib';

export type Pt = {x: number; y: number};
export type Geo = {P0: Pt; r0: number; P2: Pt; r2: number};
export type Flight = Geo & {tc: number; pc: Pt};

/* ---------- flight path of the full stop ---------- */
export function bez(g: Geo, u: number): Pt {
	const A = {x: g.P0.x, y: g.P0.y - LIFT};
	const D = g.P2;
	const B = {x: A.x + 300, y: A.y - 360};
	const C = {x: D.x - 40, y: D.y - 560}; // near-vertical drop through where the ? hook is drawn
	const m = 1 - u;
	return {
		x: m * m * m * A.x + 3 * m * m * u * B.x + 3 * m * u * u * C.x + u * u * u * D.x,
		y: m * m * m * A.y + 3 * m * m * u * B.y + 3 * m * u * u * C.y + u * u * u * D.y,
	};
}
const flightU = (ph: number) => E.inOutCubic((ph - T.launch) / FLY);

/** Moment the dot crosses the burning seam (used for the flare, the spark burst and the sound cue). */
export function withCrossing(g: Geo): Flight {
	for (let ph = T.launch; ph < T.land; ph += 1 / 480) {
		const p = bez(g, flightU(ph));
		if (p.x >= W / 2 + edgeOff(p.y, ph)) return {...g, tc: ph, pc: p};
	}
	const tc = (T.launch + T.land) / 2;
	return {...g, tc, pc: bez(g, flightU(tc))};
}

/** State of the flying dot at loop phase `ph` (as the HTML computed it each frame). */
function flightState(f: Flight, ph: number) {
	const u = flightU(ph);
	const p = bez(f, u);
	const ex = edgeAt(computeEdge(ph), p.y);
	const mix = clamp((p.x - ex + 8) / 70, 0, 1);
	const size = lerp(f.r0 * LIFTSC, f.r2, u) * (1 + 0.55 * Math.sin(Math.PI * u));
	const prog = clamp((p.x - ex) / (f.P2.x - ex), 0, 1);
	return {p, ex, mix, size, prog};
}

/* ---------- drawing helpers ---------- */
type Ctx = CanvasRenderingContext2D;
type RibbonPt = Pt & {s?: number; age?: number};
function ribbon(c: Ctx, pts: RibbonPt[], width: (k: number, q: RibbonPt) => number, stops: [number | null, string][]) {
	const n = pts.length;
	if (n < 2) return;
	const Lp: number[][] = [];
	const Rp: number[][] = [];
	for (let i = 0; i < n; i++) {
		const a = pts[Math.max(0, i - 1)];
		const b = pts[Math.min(n - 1, i + 1)];
		let dx = b.x - a.x;
		let dy = b.y - a.y;
		const d = Math.hypot(dx, dy) || 1;
		dx /= d;
		dy /= d;
		const w = width(i / (n - 1), pts[i]) / 2;
		Lp.push([pts[i].x - dy * w, pts[i].y + dx * w]);
		Rp.push([pts[i].x + dy * w, pts[i].y - dx * w]);
	}
	const t0 = pts[0];
	const t1 = pts[n - 1];
	if (Math.hypot(t1.x - t0.x, t1.y - t0.y) < 1) return;
	const g = c.createLinearGradient(t0.x, t0.y, t1.x, t1.y);
	stops.forEach((s, i) => g.addColorStop(s[0] === null ? i / Math.max(1, stops.length - 1) : s[0], s[1]));
	c.fillStyle = g;
	c.beginPath();
	c.moveTo(Lp[0][0], Lp[0][1]);
	for (let i = 1; i < n; i++) c.lineTo(Lp[i][0], Lp[i][1]);
	const h = pts[n - 1];
	const hw = width(1, h) / 2;
	c.arc(h.x, h.y, hw, Math.atan2(Lp[n - 1][1] - h.y, Lp[n - 1][0] - h.x), Math.atan2(Rp[n - 1][1] - h.y, Rp[n - 1][0] - h.x), true);
	for (let i = n - 1; i >= 0; i--) c.lineTo(Rp[i][0], Rp[i][1]);
	c.closePath();
	c.fill();
}
function inkDot(c: Ctx, x: number, y: number, r: number, alpha: number) {
	c.globalCompositeOperation = 'source-over';
	c.globalAlpha = alpha;
	const g = c.createRadialGradient(x - r * 0.2, y - r * 0.25, r * 0.1, x, y, r * 1.08);
	g.addColorStop(0, '#120904');
	g.addColorStop(0.72, '#1f1108');
	g.addColorStop(0.9, 'rgba(40,22,10,.85)');
	g.addColorStop(1, 'rgba(40,22,10,0)');
	c.fillStyle = g;
	c.beginPath();
	for (let i = 0; i <= 40; i++) {
		const a = (i / 40) * Math.PI * 2;
		const rr = r * 1.08 * (1 + 0.045 * Math.sin(a * 3 + 1.3) + 0.03 * Math.sin(a * 5 + 4.1));
		if (i) c.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
		else c.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
	}
	c.closePath();
	c.fill();
	if (r > 4) {
		c.globalAlpha = alpha * 0.4;
		c.fillStyle = 'rgba(255,236,210,1)';
		c.beginPath();
		c.ellipse(x - r * 0.36, y - r * 0.4, r * 0.2, r * 0.11, -0.6, 0, 7);
		c.fill();
	}
	c.globalAlpha = 1;
}
function inkShadow(c: Ctx, x: number, y: number, rx: number, ry: number, a: number) {
	c.save();
	c.globalCompositeOperation = 'multiply';
	c.globalAlpha = a;
	c.translate(x, y);
	c.scale(1, ry / rx);
	const g = c.createRadialGradient(0, 0, 0, 0, 0, rx);
	g.addColorStop(0, 'rgba(70,40,15,.9)');
	g.addColorStop(1, 'rgba(70,40,15,0)');
	c.fillStyle = g;
	c.beginPath();
	c.arc(0, 0, rx, 0, 7);
	c.fill();
	c.restore();
}
function edgePath(c: Ctx, edge: number[], dx: number) {
	c.beginPath();
	for (let i = 0; i < edge.length; i++) {
		const y = Math.min(H, i * 6);
		if (i) c.lineTo(edge[i] + dx, y);
		else c.moveTo(edge[i] + dx, y);
	}
}

/* ---------- analytic spark bursts ---------- */
type Spark = {vx: number; vy: number; max: number; size: number; c: RGB | number[]};
function makeBurst(seed: number, n: number, speed: number, cols: (RGB | number[])[], life: number): Spark[] {
	const R = rng(seed);
	const out: Spark[] = [];
	for (let i = 0; i < n; i++) {
		const a = R() * 6.283;
		const v = (0.2 + Math.pow(R(), 0.6) * 0.8) * speed;
		out.push({vx: Math.cos(a) * v, vy: Math.sin(a) * v, max: life * (0.5 + R() * 0.8), size: 1 + R() * 2.4, c: cols[Math.floor(R() * cols.length)]});
	}
	return out;
}
const LAND_BURST = makeBurst(4401, 90, 430, [...PAL, [255, 255, 255]], 1.5);
const CROSS_BURST = makeBurst(4402, 44, 260, [EMBER[0], EMBER[1], [255, 255, 255]], 1.1);
const DRAG = -Math.log(0.18); // velocity *= 0.18^dt
const GRAV = 30;
function drawBurst(c: Ctx, sparks: Spark[], x0: number, y0: number, age: number) {
	if (age < 0) return;
	const ek = Math.exp(-DRAG * age);
	const vt = GRAV / DRAG;
	for (const s of sparks) {
		if (age > s.max) continue;
		const x = x0 + (s.vx * (1 - ek)) / DRAG;
		const y = y0 + vt * age + ((s.vy - vt) * (1 - ek)) / DRAG;
		const a = 1 - age / s.max;
		const sz = s.size * 4 * (0.5 + a * 0.5);
		c.globalAlpha = a;
		c.drawImage(sprite(s.c), x - sz, y - sz, sz * 2, sz * 2);
	}
}

/* ---------- background: nebula, stars, career constellation ---------- */
export function drawBG(c: Ctx, t: number) {
	const {nebA, nebB, stars} = space();
	const ph = ((t % L) + L) % L;
	const fr = rng(31 + Math.round(ph * 60) * 7); // per-frame dither choice, periodic in the loop
	c.setTransform(1, 0, 0, 1, 0, 0);
	const x0 = W / 2 - 70;
	const rw = W - x0;
	c.globalCompositeOperation = 'source-over';
	c.globalAlpha = 1;
	c.fillStyle = '#04030a';
	c.fillRect(0, 0, W, H);
	c.imageSmoothingEnabled = true;
	c.imageSmoothingQuality = 'high';
	const d1 = Math.sin(t * W1) * 12;
	const d2 = Math.cos(t * W1) * 9;
	c.drawImage(nebA, x0 - 60 + d1, -40 + d2 * 0.5, rw + 120, H + 80);
	c.globalCompositeOperation = 'lighter';
	c.globalAlpha = 0.55 + 0.15 * Math.sin(t * W1 + 1);
	c.drawImage(nebB, x0 - 90 - d2, -60 - d1 * 0.4, rw + 180, H + 120);
	// fine grain + additive static dither against 8-bit banding in the dark gradients
	const grain = grainTiles();
	c.globalCompositeOperation = 'overlay';
	c.globalAlpha = 0.07;
	const tile = grain[(fr() * grain.length) | 0];
	const ox = x0 - ((fr() * 256) | 0);
	const oy = -((fr() * 256) | 0);
	for (let y = oy; y < H; y += 256) for (let x = ox; x < W; x += 256) c.drawImage(tile, x, y);
	c.globalCompositeOperation = 'lighter';
	c.globalAlpha = 1;
	const dt2 = ditherTile();
	for (let y = -91; y < H; y += 256) for (let x = x0 - 37; x < W; x += 256) c.drawImage(dt2, x, y);
	// stars
	for (const s of stars) {
		const x = x0 + s.x * rw + Math.cos(t * W1 + s.ph) * s.z * 4;
		const y = s.y * H + Math.sin(t * W1 + s.ph) * s.z * 2.5;
		const a = s.b * (0.55 + 0.45 * Math.sin(t * W1 * s.k + s.ph));
		if (s.r < 0.9) {
			c.globalAlpha = a * 0.9;
			c.fillStyle = `rgb(${s.c})`;
			const q = Math.max(0.6, s.r * 1.4);
			c.fillRect(x, y, q, q);
		} else {
			const sz = s.r * 5.5;
			c.globalAlpha = a;
			c.drawImage(sprite(s.c), x - sz, y - sz, sz * 2, sz * 2);
			if (s.r > 1.45) {
				c.globalAlpha = a * 0.35;
				c.fillStyle = `rgb(${s.c})`;
				const Ln = s.r * 9;
				c.fillRect(x - Ln, y - 0.4, Ln * 2, 0.8);
				c.fillRect(x - 0.4, y - Ln, 0.8, Ln * 2);
			}
		}
	}
	// career constellation
	const pts = CAREERS.map((k) => ({x: k.sx + Math.sin(t * W1 + k.ph) * 5, y: k.sy + Math.cos(t * W1 + k.ph * 1.3) * 4}));
	c.lineWidth = 1;
	for (const [i, j] of LINKS) {
		const a = pts[i];
		const b = pts[j];
		const g = c.createLinearGradient(a.x, a.y, b.x, b.y);
		const al = 0.13 + 0.06 * Math.sin(t * W1 + i);
		g.addColorStop(0, `rgba(170,190,255,${al})`);
		g.addColorStop(0.5, `rgba(170,190,255,${al * 0.35})`);
		g.addColorStop(1, `rgba(170,190,255,${al})`);
		c.globalAlpha = 1;
		c.strokeStyle = g;
		c.beginPath();
		c.moveTo(a.x, a.y);
		c.lineTo(b.x, b.y);
		c.stroke();
	}
	c.font = `600 14px "Inter Tight", "Segoe UI", sans-serif`;
	c.textAlign = 'center';
	c.textBaseline = 'top';
	if ('letterSpacing' in c) (c as unknown as {letterSpacing: string}).letterSpacing = '3.4px';
	CAREERS.forEach((k, i) => {
		const p = pts[i];
		const tw = 0.75 + 0.25 * Math.sin(t * 2 * W1 + k.ph * 2);
		const sz = 13 * tw;
		c.globalAlpha = 0.9;
		c.drawImage(sprite([200, 220, 255]), p.x - sz, p.y - sz, sz * 2, sz * 2);
		c.globalAlpha = 0.95;
		c.fillStyle = '#fff';
		c.beginPath();
		c.arc(p.x, p.y, 1.4, 0, 7);
		c.fill();
		c.globalAlpha = 0.5;
		c.fillStyle = 'rgb(205,214,255)';
		c.fillText(k.name, p.x + 1.7, p.y + 16);
	});
	// shooting star (fixed slot in the loop)
	const sk = (ph - 6.3) / 0.9;
	if (sk > 0 && sk < 1) {
		const vx = 640;
		const vy = 210;
		const lt = sk * 0.9;
		const x = 1330 + vx * lt;
		const y = 120 + vy * lt;
		const Lt = 0.14;
		const g = c.createLinearGradient(x - vx * Lt, y - vy * Lt, x, y);
		g.addColorStop(0, 'rgba(255,255,255,0)');
		g.addColorStop(1, `rgba(220,240,255,${0.85 * Math.sin(Math.PI * sk)})`);
		c.globalAlpha = 1;
		c.strokeStyle = g;
		c.lineWidth = 1.6;
		c.beginPath();
		c.moveTo(x - vx * Lt, y - vy * Lt);
		c.lineTo(x, y);
		c.stroke();
	}
	c.globalAlpha = 1;
	c.globalCompositeOperation = 'source-over';
}

/* ---------- foreground FX: seam, embers, the travelling full stop ---------- */
export function drawFX(c: Ctx, t: number, f: Flight) {
	const ph = ((t % L) + L) % L;
	const edge = computeEdge(t);
	c.setTransform(1, 0, 0, 1, 0, 0);
	c.clearRect(0, 0, W, H);
	c.lineJoin = 'round';
	c.lineCap = 'round';
	c.globalCompositeOperation = 'source-over';
	// soft scorch cast onto the paper + thin crisp char line
	c.save();
	c.shadowColor = 'rgba(28,10,2,.7)';
	c.shadowBlur = 24;
	c.shadowOffsetX = -9;
	edgePath(c, edge, 0);
	c.strokeStyle = 'rgba(28,10,2,.55)';
	c.lineWidth = 7;
	c.stroke();
	c.restore();
	edgePath(c, edge, -2.5);
	c.strokeStyle = 'rgba(70,24,4,.75)';
	c.lineWidth = 3.2;
	c.stroke();

	// ink droplets shed while the dot is on the paper, and the re-ink splatter
	c.fillStyle = '#22130a';
	const j0 = Math.ceil((T.launch - 0) * SIM_HZ);
	for (let j = j0; j / SIM_HZ < T.land; j++) {
		const tau = j / SIM_HZ;
		const age = ph - tau;
		if (age < 0) break;
		if (age > 1.1) continue;
		const st = flightState(f, tau);
		if (st.mix >= 1) continue;
		const R = rng(9100 + j * 31);
		if (R() >= 0.6) continue;
		const dx = (R() - 0.5) * st.size * 2.4;
		const dy = (R() - 0.5) * st.size * 2.4;
		const r = st.size * (0.12 + R() * 0.32);
		c.globalAlpha = 0.6 * (1 - age / 1.1);
		c.beginPath();
		c.arc(st.p.x + dx, st.p.y + dy, r, 0, 7);
		c.fill();
	}
	{
		const age = ph - T.reink;
		if (age >= 0 && age < 0.6) {
			const R = rng(9200);
			c.globalAlpha = 0.6 * (1 - age / 0.6);
			for (let i = 0; i < 7; i++) {
				const a = R() * 6.28;
				const d = f.r0 * 1.6 + R() * f.r0 * 3;
				const r = f.r0 * (0.12 + R() * 0.25);
				c.beginPath();
				c.arc(f.P0.x + Math.cos(a) * d, f.P0.y + Math.sin(a) * d, r, 0, 7);
				c.fill();
			}
		}
	}
	c.globalAlpha = 1;

	// the seam glow (flares when the dot crosses)
	const flare = ph >= f.tc ? Math.max(0, 1 - (ph - f.tc) * 1.2) : 0;
	const fl = 0.82 + 0.1 * Math.sin(t * 5 * W1) + 0.08 * Math.sin(t * 12 * W1) + flare * 1.4;
	c.globalCompositeOperation = 'lighter';
	const sg = c.createLinearGradient(W / 2 - 10, 0, W / 2 + 170 * (1 + flare * 0.8), 0);
	sg.addColorStop(0, `rgba(255,120,45,${Math.min(0.5, 0.16 * fl)})`);
	sg.addColorStop(0.35, `rgba(255,90,60,${Math.min(0.3, 0.06 * fl)})`);
	sg.addColorStop(1, 'rgba(255,80,60,0)');
	c.fillStyle = sg;
	c.fillRect(W / 2 - 10, 0, 190 * (1 + flare * 0.8), H);
	c.save();
	c.shadowColor = `rgba(255,120,40,${Math.min(1, 0.9 * fl)})`;
	c.shadowBlur = 26 * (1 + flare);
	edgePath(c, edge, 0);
	c.strokeStyle = `rgba(255,150,70,${Math.min(1, 0.5 * fl)})`;
	c.lineWidth = 4;
	c.stroke();
	c.shadowBlur = 8;
	c.shadowColor = 'rgba(255,200,140,.9)';
	edgePath(c, edge, 0);
	c.strokeStyle = `rgba(255,190,120,${Math.min(1, 0.55 * fl)})`;
	c.lineWidth = 2.4;
	c.stroke();
	c.restore();
	c.lineWidth = 1.6;
	for (let i = 1; i < edge.length; i++) {
		const y0 = (i - 1) * 6;
		const y1 = Math.min(H, i * 6);
		const hot = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(y0 * 0.045 + t * 4 * W1 + Math.sin(y0 * 0.013 - t * 2 * W1) * 2));
		c.strokeStyle = `rgba(255,${(215 + hot * 35) | 0},${(150 + hot * 80) | 0},${Math.min(1, 0.55 + hot * 0.45 * fl)})`;
		c.beginPath();
		c.moveTo(edge[i - 1], y0);
		c.lineTo(edge[i], y1);
		c.stroke();
	}

	// embers (analytic, periodic)
	for (const e of EMB) {
		const age = (((t - e.phase) % L) + L) % L;
		if (age > e.max) continue;
		const y0 = e.yf * H;
		const x0 = W / 2 + edgeOff(y0, t - age);
		const integ = (1 - Math.pow(KD, age * 60)) / LNK;
		const x = x0 + e.vx * age - (9 / 2.2) * (Math.cos(2.2 * age + e.ph) - Math.cos(e.ph));
		const y = y0 + e.vy * integ;
		if (y < -20) continue;
		const a = 1 - age / e.max;
		const sz0 = e.size;
		if (e.left) {
			c.globalCompositeOperation = 'source-over';
			c.globalAlpha = a * 0.75;
			c.fillStyle = '#20120a';
			c.save();
			c.translate(x, y);
			c.rotate(e.rot + e.vr * age);
			c.fillRect(-sz0 * 1.2, -sz0 * 0.6, sz0 * 2.4, sz0 * 1.2);
			c.restore();
			if (age < 0.5) {
				c.globalCompositeOperation = 'lighter';
				c.globalAlpha = (1 - age / 0.5) * 0.8;
				const sz = sz0 * 4;
				c.drawImage(sprite(EMBER[1]), x - sz, y - sz, sz * 2, sz * 2);
			}
			continue;
		}
		c.globalCompositeOperation = 'lighter';
		const cool = clamp((x - W / 2) / 190, 0, 1);
		const ec = EMBER[Math.min(3, Math.floor((age / e.max) * 4))];
		const sz = sz0 * (4 - cool * 1.5);
		c.globalAlpha = a * (1 - cool);
		c.drawImage(sprite(ec), x - sz, y - sz, sz * 2, sz * 2);
		if (cool > 0) {
			c.globalAlpha = a * cool * (0.55 + 0.45 * Math.sin(age * 6 + e.ph));
			c.drawImage(sprite(e.sc), x - sz, y - sz, sz * 2, sz * 2);
		}
	}
	c.globalAlpha = 1;

	// ---- the full stop ----
	const {P0, r0, P2, r2} = f;
	if (ph >= T.lift && ph < T.launch) {
		const k = (ph - T.lift) / (T.launch - T.lift);
		const press = k < 0.22 ? Math.sin((Math.PI * k) / 0.22) : 0;
		const v = k < 0.22 ? 0 : E.outCubic((k - 0.22) / 0.78);
		inkShadow(c, P0.x + 5 * v, P0.y + 3, r0 * (1.3 + 1.1 * v), r0 * (0.75 + 0.4 * v), 0.7 * v);
		inkDot(c, P0.x, P0.y + 2 * press - LIFT * v, r0 * (1 - 0.12 * press + (LIFTSC - 1) * v), 1);
	}
	// trail samples: one per 1/60 s of flight, kept for 0.6 s (exactly what the HTML accumulated frame by frame)
	type TP = Pt & {mix: number; s: number; col: RGB; age: number};
	const trail: TP[] = [];
	const inFlight = ph >= T.launch && ph < T.land;
	for (let j = Math.ceil(T.launch * SIM_HZ); j / SIM_HZ < T.land; j++) {
		const tau = j / SIM_HZ;
		if (tau >= ph - 1e-6) break;
		const age = ph - tau;
		if (age > 0.6) continue;
		const st = flightState(f, tau);
		trail.push({x: st.p.x, y: st.p.y, mix: st.mix, s: st.size, col: palAt(st.prog), age});
	}
	if (inFlight) {
		const st = flightState(f, ph);
		const {p, ex, mix, size, prog} = st;
		if (mix < 1 && trail.length > 2) {
			const pts = (trail.slice(-12) as RibbonPt[]).concat([{x: p.x, y: p.y}]);
			c.globalCompositeOperation = 'source-over';
			c.globalAlpha = 0.5 * (1 - mix);
			ribbon(c, pts, (k) => size * 0.85 * k * k, [
				[0, 'rgba(34,19,10,0)'],
				[1, 'rgba(34,19,10,1)'],
			]);
			c.globalAlpha = 1;
		}
		trail.push({x: p.x, y: p.y, mix, s: size, col: palAt(prog), age: 0});
		if (mix < 1) {
			const heat = clamp(1 - (ex - p.x) / 320, 0, 1);
			c.globalCompositeOperation = 'lighter';
			c.globalAlpha = 0.5 * heat * (1 - mix);
			c.drawImage(sprite(EMBER[1]), p.x - size * 7, p.y - size * 7, size * 14, size * 14);
			inkDot(c, p.x, p.y, size, 1 - mix);
		}
		if (mix > 0) {
			const col = palAt(prog);
			c.globalCompositeOperation = 'lighter';
			c.globalAlpha = 0.7 * mix;
			c.drawImage(sprite(col), p.x - size * 11, p.y - size * 11, size * 22, size * 22);
			c.globalAlpha = 0.9 * mix;
			c.drawImage(sprite(col), p.x - size * 4, p.y - size * 4, size * 8, size * 8);
			c.globalAlpha = mix;
			c.fillStyle = '#fff';
			c.beginPath();
			c.arc(p.x, p.y, size * 0.95, 0, 7);
			c.fill();
		}
		c.globalAlpha = 1;
	}
	c.globalCompositeOperation = 'lighter';
	{
		const pts = trail.filter((q) => q.mix > 0);
		if (pts.length > 2) {
			const stops = (a: number) =>
				pts.filter((q, i) => i % 4 === 0 || i === pts.length - 1).map((q) => [null, `rgba(${q.col},${a * (1 - q.age / 0.6) * q.mix})`] as [null, string]);
			const wf = (m: number) => (_k: number, q: RibbonPt) => (q.s ?? 0) * m * (1 - (q.age ?? 0) / 0.6);
			ribbon(c, pts, wf(8.5), stops(0.1));
			ribbon(c, pts, wf(3.2), stops(0.3));
			ribbon(c, pts, wf(1.5), stops(0.75));
			ribbon(c, pts, wf(0.55), [
				[0, 'rgba(255,255,255,0)'],
				[1, 'rgba(255,255,255,.85)'],
			]);
		}
	}
	// the glow that holds the ? while it is on screen
	if (ph >= T.land && ph < T.reink) {
		const fade = ph < T.unset ? 1 : 1 - (ph - T.unset) / (T.reink - T.unset - 0.1);
		const pulse = 0.8 + 0.2 * Math.sin((ph - T.land) * 2.6);
		const sz = r2 * (10 + 4 * E.outExpo(clamp((ph - T.land) / 0.6, 0, 1))) * pulse;
		c.globalAlpha = clamp(fade, 0, 1) * 0.55;
		c.drawImage(sprite(PAL[3]), P2.x - sz, P2.y - sz, sz * 2, sz * 2);
		c.globalAlpha = 1;
	}
	drawBurst(c, CROSS_BURST, f.pc.x, f.pc.y, ph - f.tc);
	drawBurst(c, LAND_BURST, P2.x, P2.y, ph - T.land);
	// landing shock rings
	for (const [delay, d] of [
		[0, 0],
		[0.14, 1],
	]) {
		const rt = ph - T.land - delay;
		if (rt < 0 || rt > 1.3) continue;
		const k = rt / 1.3;
		const rad = 12 + E.outExpo(k) * (d ? 120 : 190);
		c.globalAlpha = (1 - k) * 0.7;
		c.strokeStyle = d ? 'rgba(255,120,200,1)' : 'rgba(150,235,255,1)';
		c.lineWidth = 2.4 * (1 - k) + 0.4;
		c.beginPath();
		c.arc(P2.x, P2.y, rad, 0, 7);
		c.stroke();
	}
	c.globalAlpha = 1;
	c.globalCompositeOperation = 'source-over';
}

/* ---------- old-film overlay for the THEN side (24 fps steps, periodic: 240 ticks per loop) ---------- */
export const FILM_TICKS = L * 24;
export const filmTick = (t: number) => Math.floor((((t % L) + L) % L) * 24) % FILM_TICKS;
export function drawFilm(c: Ctx, tick: number) {
	const cv = c.canvas;
	const w = cv.width;
	const h = cv.height;
	const R = rng(9001 + tick * 977);
	const tt = tick / 24;
	const g = 128 + (R() - 0.5) * 12 + Math.sin(tt * 11 * W1) * 3 + (R() < 0.03 ? 10 : 0);
	c.globalCompositeOperation = 'source-over';
	c.globalAlpha = 1;
	c.fillStyle = `rgb(${g | 0},${g | 0},${g | 0})`;
	c.fillRect(0, 0, w, h);
	const grain = grainTiles();
	const tile = grain[(R() * grain.length) | 0];
	const ox = -((R() * 256) | 0);
	const oy = -((R() * 256) | 0);
	c.globalAlpha = 0.5;
	for (let y = oy; y < h; y += 256) for (let x = ox; x < w; x += 256) c.drawImage(tile, x, y);
	const n = R() < 0.65 ? 1 + ((R() * 3) | 0) : 0;
	for (let i = 0; i < n; i++) {
		const x = R() * w;
		const y = R() * h;
		const r = 0.5 + Math.pow(R(), 2) * 2.6;
		c.globalAlpha = 0.55 + R() * 0.4;
		c.fillStyle = R() < 0.8 ? '#000' : '#fff';
		c.beginPath();
		c.ellipse(x, y, r, r * (0.5 + R() * 0.6), R() * 3, 0, 7);
		c.fill();
	}
	// a hair that lingers for a few film frames
	for (let d = 0; d <= 6; d++) {
		const k = (tick - d + FILM_TICKS) % FILM_TICKS;
		const rk = rng(5003 + k * 131);
		if (rk() >= 0.025) continue;
		const hair = {x: rk() * w, y: rk() * h, a: rk() * 6.28, l: 20 + rk() * 50, f: 2 + ((rk() * 5) | 0)};
		if (d >= hair.f) continue;
		c.globalAlpha = 0.55;
		c.strokeStyle = '#000';
		c.lineWidth = 0.8;
		c.beginPath();
		c.moveTo(hair.x, hair.y);
		c.bezierCurveTo(
			hair.x + Math.cos(hair.a) * hair.l * 0.4 + 8, hair.y + Math.sin(hair.a) * hair.l * 0.4 - 6,
			hair.x + Math.cos(hair.a + 0.8) * hair.l * 0.8, hair.y + Math.sin(hair.a + 0.8) * hair.l * 0.8,
			hair.x + Math.cos(hair.a + 0.3) * hair.l, hair.y + Math.sin(hair.a + 0.3) * hair.l,
		);
		c.stroke();
		break;
	}
	// vertical scratches (at most two at a time)
	let shown = 0;
	for (let d = 0; d <= 84 && shown < 2; d++) {
		const k = (tick - d + FILM_TICKS) % FILM_TICKS;
		const rk = rng(7001 + k * 97);
		if (rk() >= 0.02) continue;
		const s = {x: rk() * w * 0.9, v: (rk() - 0.5) * 0.6, max: 24 + rk() * 60};
		if (d > s.max) continue;
		shown++;
		const rs = rng(7700 + tick * 13 + d);
		c.globalAlpha = 0.2 + rs() * 0.3;
		c.fillStyle = '#fff';
		const y0 = rs() < 0.3 ? rs() * h * 0.5 : 0;
		c.fillRect(s.x + s.v * d + (rs() - 0.5) * 0.8, y0, 0.9, h - y0 * rs());
	}
	c.globalAlpha = 1;
}
/** Projector-gate weave of the paper, stepped at 24 fps. */
export function weave(tick: number) {
	const R = rng(4242 + tick * 61);
	const tt = tick / 24;
	return {
		x: (R() - 0.5) * 0.9 + Math.sin(tt * 3 * W1) * 0.35,
		y: (R() - 0.5) * 0.9 + Math.sin(tt * 2 * W1) * 0.5,
	};
}
export {STARC};
