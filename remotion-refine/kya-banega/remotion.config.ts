/**
 * Note: When using the Node.JS APIs, the config file
 * doesn't apply. Instead, pass options directly to the APIs.
 *
 * All configuration options: https://remotion.dev/docs/config
 */

import { Config } from "@remotion/cli/config";

Config.setRspack(true);
Config.setVideoImageFormat("png");
Config.setOverwriteOutput(true);
Config.setDefaultPremountInSeconds(2);

// REFINED: keep film grain in every P-frame. With x264's defaults the per-frame grain is
// smoothed away between keyframes and "refreshes" on each I-frame, which shows as a faint grain
// pulse at the loop point. tune=grain + aq-mode 3 (darks) + lighter deblocking keep it constant,
// and a fixed 1 s GOP (as in the original FINAL encode) makes frame 0 an ordinary keyframe.
// Applied to whichever ffmpeg stage actually runs libx264 (with parallel encoding that is the
// "pre-stitcher"; the "stitcher" then only copies the stream and muxes audio).
Config.overrideFfmpegCommand(({args}) => {
	const y = args.lastIndexOf('-y');
	if (!args.includes('libx264') || y < 0) return args;
	// GOP = 1 s at whatever fps this composition renders at ("-r 60" or "-framerate 30/1").
	const r = args.findIndex((a) => a === '-r' || a === '-framerate');
	const [num, den = '1'] = String(r >= 0 ? args[r + 1] : '60').split('/');
	const gop = Math.max(1, Math.round(Number(num) / Number(den))) || 60;
	return [
		...args.slice(0, y),
		'-tune', 'grain',
		// At <=30 fps also cap reference frames at 4 so the file stays H.264 level 4.1, which
		// older TV / projector media players can decode (the original compat file was 4.1 too).
		'-x264-params', `aq-mode=3:deblock=-1,-1:keyint=${gop}:min-keyint=${gop}:scenecut=0${gop <= 30 ? ':ref=4' : ''}`,
		...args.slice(y),
	];
});
