import React, {useLayoutEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Audio} from '@remotion/media';
import {loadFont} from '@remotion/fonts';
import {z} from 'zod';
import {E, H, L, PAPER_H, PAPER_PAD, PAPER_W, T, W, W1, clamp, clipPolygons, computeEdge, drawPaper, lerp, phaseOf, rng, stampMask} from './lib';
import {Flight, drawBG, drawFX, drawFilm, filmTick, weave, withCrossing} from './draw';
import {CSS} from './styles';

export const kyaBanegaSchema = z.object({
	titleLeft: z.string(),
	titleRight: z.string(),
	thenLine1: z.string(),
	thenWord: z.string(),
	thenRest: z.string(),
	nowLine1: z.string(),
	nowHighlight: z.string(),
	nowRest: z.string(),
	nowRemark: z.string(),
	sound: z.boolean(),
});
export type KyaBanegaProps = z.infer<typeof kyaBanegaSchema>;

export const defaultKyaBanegaProps: KyaBanegaProps = {
	titleLeft: 'CLASS 81',
	titleRight: 'MORNING ASSEMBLY',
	thenLine1: 'Beta,',
	thenWord: 'doctor',
	thenRest: ' banega',
	nowLine1: 'Beta,',
	nowHighlight: 'tu kya',
	nowRest: ' banega',
	nowRemark: "Remarks : Whatever you choose, we're with you.",
	sound: true,
};

/* ---------- fonts (offline, from public/fonts) ---------- */
const fontsReady = Promise.all([
	loadFont({family: 'Special Elite', url: staticFile('fonts/SpecialElite.woff2'), weight: '400', display: 'block'}),
	loadFont({family: 'Inter Tight', url: staticFile('fonts/InterTight-var.woff2'), weight: '100 900', display: 'block'}),
	loadFont({family: 'Inter Tight', url: staticFile('fonts/InterTight-italic500.woff2'), weight: '500', style: 'italic', display: 'block'}),
]);

/* ---------- typewriter jitter on every typed character (seeded, like the HTML) ---------- */
type Seg = string | {u: string};
function typed(segs: Seg[], seed: number): React.ReactNode[] {
	const r = rng(seed);
	const out: React.ReactNode[] = [];
	let key = 0;
	const chars = (s: string) =>
		[...s].map((ch) => {
			if (ch === ' ' || ch === '\n') return ch;
			const dy = (r() - 0.5) * 0.06;
			const dx = (r() - 0.5) * 0.03;
			const rot = (r() - 0.5) * 2.4;
			const op = 0.74 + r() * 0.26;
			return (
				<span key={key++} className="tc" style={{transform: `translate(${dx.toFixed(3)}em,${dy.toFixed(3)}em) rotate(${rot.toFixed(2)}deg)`, opacity: op.toFixed(2)}}>
					{ch}
				</span>
			);
		});
	for (const s of segs) {
		if (typeof s === 'string') out.push(...chars(s));
		else out.push(<b key={key++}>{chars(s.u)}</b>);
	}
	return out;
}

/** Position of an element's centre in composition pixels (immune to the Studio's preview scaling). */
function centreIn(root: HTMLElement, el: Element) {
	const rr = root.getBoundingClientRect();
	const k = W / rr.width;
	const a = el.getBoundingClientRect();
	return {x: (a.left + a.width / 2 - rr.left) * k, y: (a.top + a.height / 2 - rr.top) * k, r: (a.width / 2) * k};
}

export const KyaBanega: React.FC<KyaBanegaProps> = (props) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const ph = phaseOf(t);

	const rootRef = useRef<HTMLDivElement>(null);
	const stopRef = useRef<HTMLSpanElement>(null);
	const qdotRef = useRef<SVGCircleElement>(null);
	const bgRef = useRef<HTMLCanvasElement>(null);
	const fxRef = useRef<HTMLCanvasElement>(null);
	const paperRef = useRef<HTMLCanvasElement>(null);
	const filmRef = useRef<HTMLCanvasElement>(null);

	const [fontHandle] = useState(() => delayRender('Loading fonts'));
	const [fontsOk, setFontsOk] = useState(false);
	const [flight, setFlight] = useState<Flight | null>(null);
	const [measureHandle] = useState(() => delayRender('Measuring the full stop and the question mark'));

	useLayoutEffect(() => {
		fontsReady
			.then(() => document.fonts.ready)
			.then(() => {
				setFontsOk(true);
				continueRender(fontHandle);
			});
	}, [fontHandle]);

	// Measure where the full stop sits and where the ? dot lands (depends on fonts + text props).
	useLayoutEffect(() => {
		if (!fontsOk || !rootRef.current || !stopRef.current || !qdotRef.current) return;
		const a = centreIn(rootRef.current, stopRef.current);
		const b = centreIn(rootRef.current, qdotRef.current);
		const r0 = ((stopRef.current.offsetWidth || 1) / 2);
		setFlight(withCrossing({P0: {x: a.x, y: a.y}, r0, P2: {x: b.x, y: b.y}, r2: b.r}));
		continueRender(measureHandle);
	}, [fontsOk, measureHandle, props.thenLine1, props.thenWord, props.thenRest, props.nowLine1, props.nowHighlight, props.nowRest]);

	useLayoutEffect(() => {
		if (paperRef.current) drawPaper(paperRef.current);
	}, []);

	useLayoutEffect(() => {
		if (!fontsOk) return;
		const bg = bgRef.current?.getContext('2d');
		if (bg) drawBG(bg, t);
		const fl = filmRef.current?.getContext('2d');
		if (fl) drawFilm(fl, filmTick(t));
		const fx = fxRef.current?.getContext('2d');
		if (fx && flight) drawFX(fx, t, flight);
	}, [t, flight, fontsOk]);

	const clips = useMemo(() => clipPolygons(computeEdge(t)), [t]);
	const wv = weave(filmTick(t));

	// DOM states — all derived from the loop phase
	let so = 0;
	let ss = 1;
	if (ph < T.lift) so = 1;
	else if (ph >= T.reink) {
		const k = clamp((ph - T.reink) / 0.5, 0, 1);
		so = clamp(k / 0.1, 0, 1);
		ss = lerp(1.35, 1, E.outBack(clamp(k / 0.55, 0, 1)));
	}
	let dotO = 0;
	let hookOff = 1;
	let hookO = 1;
	if (ph >= T.land && ph < T.unset) {
		dotO = 1;
		hookOff = 1 - E.outCubic(clamp((ph - T.land) / (T.drawn - T.land), 0, 1));
	} else if (ph >= T.unset && ph < T.reink) {
		const f = clamp(1 - (ph - T.unset) / (T.reink - T.unset - 0.1), 0, 1);
		dotO = f;
		hookOff = 0;
		hookO = f;
	}
	const fk = (ph - T.land) / 1.3;
	const flash = fk >= 0 && fk < 1 ? `brightness(${(1 + 0.55 * (1 - E.outCubic(fk))).toFixed(3)})` : 'none';
	const gradPos = `${(50 + 50 * Math.sin(t * W1)).toFixed(2)}% 0`;
	const mask = stampMask();

	return (
		<AbsoluteFill ref={rootRef} className="kb" style={{backgroundColor: '#04030a', overflow: 'hidden'}}>
			<style>{CSS}</style>
			<svg width="0" height="0" style={{position: 'absolute'}}>
				<filter id="rough" x="-5%" y="-10%" width="110%" height="120%">
					<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={4} result="n" />
					<feDisplacementMap in="SourceGraphic" in2="n" scale={2.6} xChannelSelector="R" yChannelSelector="G" />
				</filter>
			</svg>

			<canvas ref={bgRef} id="bg" width={W} height={H} />

			{/* ---------------- THEN ---------------- */}
			<div id="past" style={{clipPath: clips.past}}>
				<div id="pastWrap" style={{translate: `${wv.x.toFixed(2)}px ${wv.y.toFixed(2)}px`}}>
					<canvas ref={paperRef} id="paper" width={PAPER_W} height={PAPER_H} style={{left: -PAPER_PAD, top: -PAPER_PAD}} />
					<div className="stage">
						<div className="form tw">
							{typed(
								['FILE NO. 1998/FAM-07\nSUBJECT    : Future of Beta\nCAREER     : [', {u: 'X'}, '] Doctor   [ ] Engineer\nHOBBIES    : Not required\nBENCHMARK  : Sharma ji ka beta\nDECIDED BY : Papa, Mummy, Chacha ji'],
								11,
							)}
						</div>
						<div className="then-lab tw">{typed(['THEN'], 18)}</div>
						<div className="then-sub tw">{typed(['the future was decided.'], 25)}</div>

						<div className="past-text tw rough">
							<div className="l1">{typed([props.thenLine1], 32)}</div>
							<div className="l2">
								<span className="doctor">
									<span>{typed([props.thenWord], 39)}</span>
									<svg className="pencil" viewBox="0 0 320 30" preserveAspectRatio="none">
										<path d="M4 9 C 70 4, 150 12, 240 6 S 300 8, 316 5" strokeWidth={3.2} />
										<path d="M14 20 C 90 15, 170 22, 250 16 S 300 18, 312 15" strokeWidth={2.4} />
									</svg>
								</span>
								<span>{typed([props.thenRest], 46)}</span>
								<span ref={stopRef} className="stop" style={{opacity: so.toFixed(3), scale: ss.toFixed(3)}} />
							</div>
						</div>

						<div className="stamp rough" style={{maskImage: mask, WebkitMaskImage: mask}}>
							<div className="in">
								<div className="big">APPROVED</div>
								<div className="small">BY PAPA &amp; MUMMY</div>
							</div>
						</div>

						<div className="remark tw">
							{typed(['Remarks : Arts? '], 53)}
							<span className="strike">
								{typed(['Not an option.'], 60)}
								<svg viewBox="0 0 100 40" preserveAspectRatio="none">
									<path d="M6 22 C 4 6, 92 2, 95 18 C 97 34, 10 38, 4 24" fill="none" stroke="#a8221a" strokeWidth={1.8} strokeLinecap="round" opacity={0.8} />
								</svg>
							</span>
						</div>

						<div className="title t-past sans">{props.titleLeft}</div>
					</div>
				</div>
				<div id="vig" />
				<canvas ref={filmRef} id="film" width={700} height={720} />
			</div>

			<canvas ref={fxRef} id="fx" width={W} height={H} />

			{/* ---------------- NOW ---------------- */}
			<div id="present" style={{clipPath: clips.present}}>
				<div className="stage sans">
					<div className="now-file">
						{'FILE NO. 2026/YOU\nOPTIONS : '}
						<em>∞</em>
						{'\nDECIDED BY : YOU — WITH US'}
					</div>
					<div className="now-lab">NOW</div>
					<div className="now-sub">the future is discovered.</div>
					<div className="now-text">
						<div className="l1">{props.nowLine1}</div>
						<div className="l2" style={{filter: flash}}>
							<span className="grad" style={{backgroundPosition: gradPos}}>
								{props.nowHighlight}
							</span>
							{props.nowRest}
							<svg className="q" viewBox="0 0 60 100" aria-hidden="true">
								<defs>
									<linearGradient id="qg" x1="0" y1="0" x2="0.4" y2="1">
										<stop offset="0" stopColor="#c3a6ff" />
										<stop offset="1" stopColor="#6cf0ff" />
									</linearGradient>
								</defs>
								<path className="qhook" pathLength={1} d="M30 66 L30 62 C30 47 47 45 47 30 C47 10 13 11 13 30" style={{strokeDashoffset: hookOff.toFixed(4), opacity: hookO.toFixed(3)}} />
								<circle ref={qdotRef} className="qdot" cx={30} cy={88} r={9} style={{opacity: dotO.toFixed(3)}} />
							</svg>
						</div>
					</div>
					<div className="now-remark">{props.nowRemark}</div>
					<div className="title t-now">{props.titleRight}</div>
				</div>
			</div>

			{props.sound ? <Audio src={staticFile('soundtrack.wav')} loop /> : null}
		</AbsoluteFill>
	);
};

export const LOOP_SECONDS = L;
