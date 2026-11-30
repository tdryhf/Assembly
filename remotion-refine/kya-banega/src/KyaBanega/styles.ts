// Styles ported from slide1-FINAL.html. Lines marked "REFINED" differ from the original;
// see REFINEMENTS.md for the reasoning.
export const CSS = `
.kb, .kb *{margin:0;padding:0;box-sizing:border-box}
.kb{-webkit-font-smoothing:antialiased;--ink:#2a1a0c}
.kb #bg, .kb #fx{position:absolute;inset:0;width:1920px;height:1080px;display:block}
.kb #fx{pointer-events:none}
.kb #past{position:absolute;inset:0;isolation:isolate;overflow:hidden}
.kb #pastWrap{position:absolute;inset:0}
.kb #paper{position:absolute}
.kb #vig{position:absolute;inset:0;pointer-events:none;mix-blend-mode:multiply;
  background:
    radial-gradient(ellipse 34% 62% at 25% 50%,rgba(0,0,0,0) 30%,rgba(70,38,12,.24) 84%,rgba(40,18,4,.52) 100%),
    linear-gradient(90deg,rgba(0,0,0,0) 36%,rgba(90,40,10,.22) 46%,rgba(45,16,3,.5) 50.5%)}
.kb #film{position:absolute;left:0;top:0;width:1050px;height:1080px;mix-blend-mode:overlay;pointer-events:none}
.kb #present{position:absolute;inset:0;pointer-events:none}
.kb .stage{position:absolute;left:0;top:0;width:1920px;height:1080px}

/* ---------- THEN ---------- */
.kb .tw{font-family:'Special Elite','Courier New',Courier,monospace;color:var(--ink)}
.kb .tc{display:inline-block}
.kb .rough{filter:url(#rough)}
.kb .then-lab{position:absolute;left:0;width:904px;top:128px;text-align:right;font-size:32px;letter-spacing:.42em;opacity:.9}       /* REFINED */
.kb .then-sub{position:absolute;left:0;width:904px;top:180px;text-align:right;font-size:22px;letter-spacing:.06em;opacity:.8}       /* REFINED */
.kb .past-text{position:absolute;left:0;width:960px;top:394px;text-align:center;text-shadow:0 0 1px rgba(42,26,12,.55),.6px .7px 0 rgba(42,26,12,.22)}
.kb .past-text .l1{font-size:72px;line-height:104px;opacity:.92}                                                                       /* REFINED */
.kb .past-text .l2{font-size:98px;line-height:134px;white-space:nowrap}                                                                  /* REFINED */
.kb .doctor{position:relative;display:inline-block}
.kb .pencil{position:absolute;left:-5%;width:110%;bottom:-.2em;height:.34em;overflow:visible;opacity:.82}
.kb .pencil path{fill:none;stroke:#a8221a;stroke-linecap:round}
.kb .stop{display:inline-block;width:.19em;height:.19em;margin-left:.05em;border-radius:50%;vertical-align:baseline;
  background:radial-gradient(circle at 46% 44%,#23140a 0 52%,rgba(35,20,10,.75) 64%,rgba(35,20,10,0) 74%)}
.kb .form{position:absolute;left:74px;top:62px;font-size:18px;line-height:28px;white-space:pre;opacity:.62;transform:rotate(-1.1deg);transform-origin:0 0} /* REFINED */
.kb .form b{font-weight:normal;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.kb .remark{position:absolute;left:80px;top:936px;font-size:26px;white-space:pre;opacity:.86;transform:rotate(.8deg)}                  /* REFINED */
.kb .remark .strike{position:relative}
.kb .remark .strike svg{position:absolute;left:-8%;top:-30%;width:116%;height:160%;overflow:visible}
.kb .stamp{position:absolute;left:452px;top:668px;transform:rotate(-8.5deg);color:#a51d15;border:6px solid currentColor;padding:6px;opacity:.76;mix-blend-mode:multiply;
  -webkit-mask-size:300px 300px;mask-size:300px 300px}
.kb .stamp .in{border:2px solid currentColor;padding:8px 26px 10px;text-align:center}
.kb .stamp .big{font:900 62px/1 'Inter Tight','Arial Black',Impact,sans-serif;letter-spacing:.1em;padding-left:.1em}
.kb .stamp .small{font:900 21px/1 'Inter Tight',Arial,sans-serif;letter-spacing:.22em;margin-top:9px;padding-left:.22em}               /* REFINED */

/* ---------- NOW ---------- */
.kb .sans{font-family:'Inter Tight','Segoe UI',Arial,sans-serif}
.kb .now-lab{position:absolute;left:1016px;top:132px;font-weight:600;font-size:30px;letter-spacing:.5em;color:rgba(255,255,255,.94);text-shadow:0 0 18px rgba(140,160,255,.6)} /* REFINED */
.kb .now-sub{position:absolute;left:1016px;top:182px;font-style:italic;font-weight:500;font-size:22px;letter-spacing:.04em;color:rgba(220,225,255,.8)} /* REFINED */
.kb .now-file{position:absolute;right:74px;top:62px;text-align:right;font-weight:600;font-size:15px;line-height:28px;letter-spacing:.2em;color:rgba(210,220,255,.66);white-space:pre} /* REFINED */
.kb .now-file em{font-style:normal;color:rgba(130,235,255,.85)}
.kb .now-text{position:absolute;left:960px;width:960px;top:390px;text-align:center;font-weight:800;color:#fff;letter-spacing:-.025em;
  text-shadow:0 0 42px rgba(150,130,255,.38),0 2px 0 rgba(0,0,0,.25)}
.kb .now-text .l1{font-size:74px;line-height:104px;font-weight:600;opacity:.94;letter-spacing:-.01em}                                  /* REFINED */
.kb .now-text .l2{font-size:112px;line-height:134px;white-space:nowrap}                                                                 /* REFINED */
.kb .grad{background:linear-gradient(100deg,#ffb35c 0%,#ff4f9a 30%,#8b5cff 62%,#3fe0ff 100%);background-size:220% 100%;
  -webkit-background-clip:text;background-clip:text;color:transparent;text-shadow:none;filter:drop-shadow(0 0 22px rgba(255,79,154,.32))}
.kb .q{display:inline-block;width:.52em;height:.8em;vertical-align:baseline;overflow:visible;margin-left:.01em;filter:drop-shadow(0 0 10px rgba(63,224,255,.75)) drop-shadow(0 0 30px rgba(120,110,255,.45))}
.kb .qhook{fill:none;stroke:url(#qg);stroke-width:15.5;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1 1}
.kb .qdot{fill:#9af3ff}
.kb .now-remark{position:absolute;right:80px;top:936px;text-align:right;font-style:italic;font-weight:500;font-size:27px;color:rgba(232,236,255,.9)} /* REFINED */

/* ---------- title, split by the seam ---------- */
.kb .title{position:absolute;top:986px;font-weight:600;font-size:24px;letter-spacing:.55em;white-space:nowrap;line-height:30px}         /* REFINED */
.kb .title::before,.kb .title::after{content:"";display:inline-block;width:90px;height:1px;vertical-align:middle;background:currentColor;opacity:.5}
.kb .title.t-past{right:1044px;color:rgba(42,26,12,.9)}
.kb .title.t-past::after{display:none}
.kb .title.t-past::before{margin-right:34px}
.kb .title.t-now{left:1044px;padding-left:.55em;color:rgba(255,255,255,.9);text-shadow:0 0 18px rgba(150,160,255,.55)}
.kb .title.t-now::before{display:none}
.kb .title.t-now::after{margin-left:34px}
`;
