// Shared constants, maths and cached procedural assets for the "Kya Banega?" walk-in loop.
// Ported from slide1-FINAL.html. Every per-frame value here is a pure function of time,
// so Remotion can render any frame in any order (and in parallel tabs) and get the same pixels.

export const W = 1920;
export const H = 1080;
export const L = 10; // seconds per loop
export const W1 = (2 * Math.PI) / L; // every ambient motion uses integer multiples of W1 -> seamless loop
export const SIM_HZ = 60; // trail / droplet sampling rate (independent of composition fps)

// Timeline inside one loop (seconds)
export const T = {lift: 1.4, launch: 2.0, land: 4.3, drawn: 5.1, unset: 8.85, reink: 9.3};
export const FLY = T.land - T.launch;
export const LIFT = 22;
export const LIFTSC = 1.7;

export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const E = {
	inOutCubic: (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
	outCubic: (t: number) => 1 - Math.pow(1 - t, 3),
	outExpo: (t: number) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
	outBack: (t: number) => {
		const c1 = 1.70158;
		const c3 = c1 + 1;
		return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
	},
};
export const phaseOf = (t: number) => ((t % L) + L) % L;

// mulberry32
export function rng(seed: number) {
	return () => {
		seed |= 0;
		seed = (seed + 0x6d2b79f5) | 0;
		let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
		t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
		return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
	};
}

export type RGB = [number, number, number];
export const PAL: RGB[] = [
	[255, 179, 92],
	[255, 79, 154],
	[139, 92, 255],
	[63, 224, 255],
];
export const EMBER: RGB[] = [
	[255, 244, 214],
	[255, 196, 102],
	[255, 134, 44],
	[200, 64, 16],
];
export const STARC: RGB[] = [
	[205, 226, 255],
	[255, 255, 255],
	[170, 196, 255],
	[255, 214, 236],
];
export function palAt(p: number): RGB {
	p = clamp(p, 0, 1) * (PAL.length - 1);
	const i = Math.min(PAL.length - 2, Math.floor(p));
	const f = p - i;
	return [0, 1, 2].map((k) => Math.round(lerp(PAL[i][k], PAL[i + 1][k], f))) as RGB;
}

const mk = (w: number, h: number) => {
	const c = document.createElement('canvas');
	c.width = w;
	c.height = h;
	return c;
};

/* ---------- radial glow sprites ---------- */
const spriteCache: Record<string, HTMLCanvasElement> = {};
export function sprite(rgb: RGB | number[]) {
	const key = rgb.join(',');
	if (spriteCache[key]) return spriteCache[key];
	const s = mk(64, 64);
	const c = s.getContext('2d')!;
	const g = c.createRadialGradient(32, 32, 0, 32, 32, 32);
	g.addColorStop(0, `rgba(${key},1)`);
	g.addColorStop(0.16, `rgba(${key},.85)`);
	g.addColorStop(0.42, `rgba(${key},.2)`);
	g.addColorStop(1, `rgba(${key},0)`);
	c.fillStyle = g;
	c.fillRect(0, 0, 64, 64);
	return (spriteCache[key] = s);
}

/* ---------- grain tiles ---------- */
let _grain: HTMLCanvasElement[] | null = null;
export function grainTiles() {
	if (_grain) return _grain;
	const gr = rng(404);
	_grain = [0, 1, 2, 3].map(() => {
		const c = mk(256, 256);
		const x = c.getContext('2d')!;
		const d = x.createImageData(256, 256);
		for (let i = 0; i < d.data.length; i += 4) {
			const v = 128 + ((gr() + gr() + gr()) / 3 - 0.5) * 2 * 95;
			d.data[i] = d.data[i + 1] = d.data[i + 2] = v;
			d.data[i + 3] = 255;
		}
		x.putImageData(d, 0, 0);
		return c;
	});
	return _grain;
}
let _dgrain: HTMLCanvasElement | null = null;
export function ditherTile() {
	if (_dgrain) return _dgrain;
	const dr = rng(313);
	const c = mk(256, 256);
	const x = c.getContext('2d')!;
	const d = x.createImageData(256, 256);
	for (let i = 0; i < d.data.length; i += 4) {
		const v = Math.round((dr() + dr()) * 2.6);
		d.data[i] = v;
		d.data[i + 1] = v;
		d.data[i + 2] = Math.round(v * 1.15);
		d.data[i + 3] = 255;
	}
	x.putImageData(d, 0, 0);
	return (_dgrain = c);
}

/* ---------- stamp grunge mask ---------- */
let _stampMask: string | null = null;
export function stampMask() {
	if (_stampMask) return _stampMask;
	const c = mk(300, 300);
	const x = c.getContext('2d')!;
	const r = rng(99);
	x.fillStyle = '#000';
	x.fillRect(0, 0, 300, 300);
	x.globalCompositeOperation = 'destination-out';
	for (let i = 0; i < 1400; i++) {
		x.globalAlpha = 0.15 + r() * 0.85;
		x.beginPath();
		x.arc(r() * 300, r() * 300, 0.4 + Math.pow(r(), 4) * 4.6, 0, 7);
		x.fill();
	}
	for (let i = 0; i < 40; i++) {
		x.globalAlpha = 0.1 + r() * 0.35;
		const gx = r() * 300;
		const gy = r() * 300;
		const grd = 10 + r() * 40;
		const g = x.createRadialGradient(gx, gy, 0, gx, gy, grd);
		g.addColorStop(0, '#000');
		g.addColorStop(1, 'rgba(0,0,0,0)');
		x.fillStyle = g;
		x.fillRect(gx - grd, gy - grd, grd * 2, grd * 2);
	}
	return (_stampMask = `url(${c.toDataURL()})`);
}

/* ---------- aged paper (static) ---------- */
export const PAPER_PAD = 12;
export const PAPER_W = Math.ceil(W / 2 + 90) + PAPER_PAD * 2;
export const PAPER_H = H + PAPER_PAD * 2;
export function drawPaper(canvas: HTMLCanvasElement) {
	const pad = PAPER_PAD;
	const w = PAPER_W;
	const h = PAPER_H;
	canvas.width = w;
	canvas.height = h;
	const c = canvas.getContext('2d')!;
	c.setTransform(1, 0, 0, 1, pad, pad);
	const r = rng(7);
	const cx = W / 4;
	const cy = H * 0.47;
	const g = c.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W / 2, H) * 0.85);
	g.addColorStop(0, '#f0d8a6');
	g.addColorStop(0.4, '#deb57d');
	g.addColorStop(0.75, '#b78a52');
	g.addColorStop(1, '#80562a');
	c.fillStyle = g;
	c.fillRect(-pad, -pad, w, h);
	for (let i = 0; i < 110; i++) {
		const x = r() * w;
		const y = r() * h;
		const rad = 30 + r() * 240;
		const dark = r() < 0.6;
		const a = 0.02 + r() * 0.05;
		const gg = c.createRadialGradient(x, y, 0, x, y, rad);
		gg.addColorStop(0, dark ? `rgba(110,68,28,${a})` : `rgba(255,242,210,${a})`);
		gg.addColorStop(1, 'rgba(0,0,0,0)');
		c.fillStyle = gg;
		c.fillRect(x - rad, y - rad, rad * 2, rad * 2);
	}
	c.lineCap = 'round';
	for (let i = 0; i < 2600; i++) {
		const x = r() * w;
		const y = r() * h;
		const l = 3 + r() * 15;
		const a = r() * Math.PI;
		c.strokeStyle = r() < 0.5 ? `rgba(90,58,24,${0.035 + r() * 0.06})` : `rgba(255,246,222,${0.05 + r() * 0.08})`;
		c.lineWidth = 0.35 + r() * 0.8;
		c.beginPath();
		c.moveTo(x, y);
		c.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + (r() - 0.5) * 3, y + Math.sin(a) * l * 0.5 + (r() - 0.5) * 3, x + Math.cos(a) * l, y + Math.sin(a) * l);
		c.stroke();
	}
	for (let i = 0; i < 7000; i++) {
		const s = 0.5 + r() * 1.4;
		c.fillStyle = r() < 0.72 ? `rgba(70,44,18,${0.05 + r() * 0.13})` : `rgba(255,250,236,${0.06 + r() * 0.12})`;
		c.fillRect(r() * w, r() * h, s, s);
	}
	for (let i = 0; i < 34; i++) {
		const x = r() * w * 0.95;
		const y = r() * h;
		const rad = 1.5 + Math.pow(r(), 2) * 9;
		const gg = c.createRadialGradient(x, y, 0, x, y, rad);
		gg.addColorStop(0, `rgba(120,66,22,${0.12 + r() * 0.2})`);
		gg.addColorStop(1, 'rgba(120,66,22,0)');
		c.fillStyle = gg;
		c.fillRect(x - rad, y - rad, rad * 2, rad * 2);
	}
	// fold lines
	const fy = H * 0.69;
	let fg = c.createLinearGradient(0, fy - 10, 0, fy + 10);
	fg.addColorStop(0, 'rgba(255,246,226,0)');
	fg.addColorStop(0.45, 'rgba(255,246,226,.16)');
	fg.addColorStop(0.52, 'rgba(70,40,12,.16)');
	fg.addColorStop(1, 'rgba(70,40,12,0)');
	c.fillStyle = fg;
	c.fillRect(-pad, fy - 10, w, 20);
	const fx0 = W * 0.13;
	fg = c.createLinearGradient(fx0 - 8, 0, fx0 + 8, 0);
	fg.addColorStop(0, 'rgba(255,246,226,0)');
	fg.addColorStop(0.45, 'rgba(255,246,226,.09)');
	fg.addColorStop(0.55, 'rgba(70,40,12,.09)');
	fg.addColorStop(1, 'rgba(70,40,12,0)');
	c.fillStyle = fg;
	c.fillRect(fx0 - 8, -pad, 16, h);
	// tea-cup rings
	const ring = (tx: number, ty: number, rad: number, arcs: number, alpha: number) => {
		const ig = c.createRadialGradient(tx, ty, 0, tx, ty, rad);
		ig.addColorStop(0, `rgba(150,95,40,${alpha * 0.35})`);
		ig.addColorStop(0.92, `rgba(150,95,40,${alpha * 0.5})`);
		ig.addColorStop(1, 'rgba(150,95,40,0)');
		c.fillStyle = ig;
		c.beginPath();
		c.arc(tx, ty, rad, 0, 7);
		c.fill();
		for (let k = 0; k < arcs; k++) {
			c.strokeStyle = `rgba(118,66,22,${alpha * (0.5 + r())})`;
			c.lineWidth = 1.5 + r() * 4.5;
			const a0 = r() * 6.28;
			c.beginPath();
			c.arc(tx + (r() - 0.5) * 3, ty + (r() - 0.5) * 3, rad + (r() - 0.5) * 4, a0, a0 + 0.4 + r() * 1.8);
			c.stroke();
		}
	};
	ring(205, 850, 74, 46, 0.11);
	ring(238, 826, 72, 18, 0.06);
	const sg = c.createRadialGradient(430, 232, 0, 430, 232, 26);
	sg.addColorStop(0, 'rgba(40,25,12,.10)');
	sg.addColorStop(1, 'rgba(40,25,12,0)');
	c.fillStyle = sg;
	c.fillRect(400, 202, 60, 60);
}

/* ---------- nebula, stars, constellation (static data) ---------- */
type Blob = {x: number; y: number; r: number; c: string; dark?: boolean};
function makeNebula(blobs: Blob[], base: string[] | null, blur: number, seed: number) {
	const rw = W / 2 + 120;
	const cw = Math.max(64, Math.round(rw / 2.5));
	const ch = Math.max(64, Math.round(H / 2.5));
	const c = mk(cw, ch);
	const x = c.getContext('2d')!;
	const r = rng(seed);
	if (base) {
		const g = x.createLinearGradient(0, 0, cw, ch);
		base.forEach((col, i) => g.addColorStop(i / (base.length - 1), col));
		x.fillStyle = g;
		x.fillRect(0, 0, cw, ch);
	}
	x.filter = `blur(${blur}px)`;
	blobs.forEach((b) => {
		const bx = b.x * cw;
		const by = b.y * ch;
		const br = b.r * Math.max(cw, ch);
		const g = x.createRadialGradient(bx, by, 0, bx, by, br);
		g.addColorStop(0, b.c);
		g.addColorStop(1, 'rgba(0,0,0,0)');
		x.globalCompositeOperation = b.dark ? 'source-over' : 'lighter';
		x.fillStyle = g;
		x.fillRect(bx - br, by - br, br * 2, br * 2);
	});
	x.filter = 'none';
	x.globalCompositeOperation = 'lighter';
	for (let i = 0; i < 260; i++) {
		x.fillStyle = `rgba(255,255,255,${0.1 + r() * 0.35})`;
		x.fillRect(r() * cw, r() * ch, 0.6, 0.6);
	}
	return c;
}

export type Star = {x: number; y: number; z: number; r: number; ph: number; k: number; c: RGB; b: number};
export type Space = {nebA: HTMLCanvasElement; nebB: HTMLCanvasElement; stars: Star[]};
let _space: Space | null = null;
export function space(): Space {
	if (_space) return _space;
	const nebA = makeNebula(
		[
			{x: 0.03, y: 0.5, r: 0.42, c: 'rgba(255,120,50,.42)'},
			{x: 0.08, y: 0.15, r: 0.25, c: 'rgba(255,90,80,.18)'},
			{x: 0.38, y: 0.22, r: 0.5, c: 'rgba(120,58,255,.34)'},
			{x: 0.74, y: 0.12, r: 0.42, c: 'rgba(40,170,255,.26)'},
			{x: 0.86, y: 0.86, r: 0.5, c: 'rgba(255,46,140,.26)'},
			{x: 0.46, y: 0.84, r: 0.38, c: 'rgba(86,40,210,.3)'},
			{x: 0.6, y: 0.5, r: 0.3, c: 'rgba(0,0,0,.35)', dark: true},
			{x: 0.25, y: 0.7, r: 0.18, c: 'rgba(0,0,0,.25)', dark: true},
		],
		['#140a26', '#0a0718', '#04050f'],
		6,
		21,
	);
	const r = rng(55);
	const wisps: Blob[] = [];
	for (let i = 0; i < 46; i++) {
		const col = [
			[63, 224, 255],
			[255, 79, 154],
			[139, 92, 255],
			[255, 170, 90],
		][Math.floor(r() * 4)];
		wisps.push({x: r(), y: r(), r: 0.04 + r() * 0.12, c: `rgba(${col},${0.05 + r() * 0.09})`});
	}
	const nebB = makeNebula(wisps, null, 3, 77);
	const sr = rng(3);
	const stars: Star[] = [];
	for (let i = 0; i < 760; i++) {
		const z = 0.15 + Math.pow(sr(), 1.6) * 0.85;
		stars.push({
			x: sr(),
			y: sr(),
			z,
			r: (0.35 + Math.pow(sr(), 3.2) * 2.1) * z,
			ph: sr() * 6.28,
			k: 1 + Math.floor(sr() * 4),
			c: STARC[Math.floor(sr() * STARC.length)],
			b: 0.35 + sr() * 0.65,
		});
	}
	return (_space = {nebA, nebB, stars});
}

export const CAREERS = (
	[
		['ARTIST', 1180, 302],
		['CODER', 1385, 246],
		['PILOT', 1560, 322],
		['MUSICIAN', 1712, 236],
		['SCIENTIST', 1842, 306],
		['DOCTOR', 1150, 762],
		['CHEF', 1320, 852],
		['ATHLETE', 1494, 748],
		['WRITER', 1656, 846],
		['DESIGNER', 1812, 760],
	] as [string, number, number][]
).map((c, i) => ({name: c[0], sx: c[1], sy: c[2], ph: i * 1.7}));
export const LINKS = [
	[0, 1],
	[1, 3],
	[1, 2],
	[2, 4],
	[3, 4],
	[5, 6],
	[6, 7],
	[7, 8],
	[8, 9],
	[7, 9],
];

/* ---------- the burning seam (periodic in L) ---------- */
export const STEP = 6;
const JIT = (() => {
	const r = rng(808);
	return Array.from({length: 512}, () => r() * 2 - 1);
})();
export function edgeOff(u: number, t: number, i?: number) {
	return Math.sin(u * 0.011 + t * W1) * 7 + Math.sin(u * 0.029 - t * W1) * 3.6 + Math.sin(u * 0.073 + t * 2 * W1) * 1.7 + (i === undefined ? 0 : JIT[i % 512] * 1.15);
}
export function computeEdge(t: number) {
	const edge: number[] = [];
	const n = Math.ceil(H / STEP);
	for (let i = 0; i <= n; i++) {
		const y = Math.min(H, i * STEP);
		edge.push(W / 2 + edgeOff(y, t, i));
	}
	return edge;
}
export function edgeAt(edge: number[], y: number) {
	const f = clamp(y / STEP, 0, edge.length - 1);
	const i = Math.floor(f);
	const j = Math.min(edge.length - 1, i + 1);
	return lerp(edge[i], edge[j], f - i);
}
export function clipPolygons(edge: number[]) {
	let a = 'polygon(0px 0px';
	let b = `polygon(${W}px 0px`;
	for (let i = 0; i < edge.length; i++) {
		const y = Math.min(H, i * STEP);
		const p = `,${edge[i].toFixed(1)}px ${y}px`;
		a += p;
		b += p;
	}
	a += `,0px ${H}px)`;
	b += `,${W}px ${H}px)`;
	return {past: a, present: b};
}

/* ---------- embers: analytic & periodic ---------- */
export const EMB = (() => {
	const r = rng(1234);
	const out: {phase: number; max: number; yf: number; left: boolean; vx: number; vy: number; size: number; ph: number; rot: number; vr: number; sc: RGB}[] = [];
	for (let i = 0; i < 340; i++) {
		const left = r() < 0.2;
		out.push({
			phase: r() * L,
			max: left ? 2 + r() * 3 : 2.5 + r() * 5.5,
			yf: r(),
			left,
			vx: left ? -(8 + r() * 26) : 14 + r() * 62,
			vy: -(6 + r() * 34),
			size: 0.6 + r() * 1.9,
			ph: r() * 6.28,
			rot: r() * 6,
			vr: (r() - 0.5) * 4,
			sc: STARC[Math.floor(r() * STARC.length)],
		});
	}
	return out;
})();
export const KD = 0.996;
export const LNK = -60 * Math.log(KD);
