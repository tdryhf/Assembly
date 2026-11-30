import {Composition, Folder} from 'remotion';
import {KyaBanega, kyaBanegaSchema, LOOP_SECONDS} from './KyaBanega/KyaBanega';

// "Kya Banega?" — Class 81 morning assembly, slide 1 walk-in loop.
// defaultProps are written inline so edits in the Studio props panel save back here.
// One 10 s cycle loops seamlessly; the longer compositions just play the same cycle repeatedly.
export const MyComposition = () => {
	return (
		<Folder name="Slide1">
			<Composition
				id="KyaBanega"
				component={KyaBanega}
				schema={kyaBanegaSchema}
				defaultProps={{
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
				}}
				durationInFrames={LOOP_SECONDS * 60}
				fps={60}
				width={1920}
				height={1080}
			/>
			<Composition
				id="KyaBanega-30fps"
				component={KyaBanega}
				schema={kyaBanegaSchema}
				defaultProps={{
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
				}}
				durationInFrames={LOOP_SECONDS * 30}
				fps={30}
				width={1920}
				height={1080}
			/>
			<Composition
				id="KyaBanega-1min"
				component={KyaBanega}
				schema={kyaBanegaSchema}
				defaultProps={{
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
				}}
				durationInFrames={LOOP_SECONDS * 6 * 30}
				fps={30}
				width={1920}
				height={1080}
			/>
		</Folder>
	);
};
