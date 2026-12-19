import React from "react";
import { AbsoluteFill, Easing, Img, OffthreadVideo, interpolate, staticFile, useCurrentFrame } from "remotion";
import { noise2D } from "@remotion/noise";
import meta from "../public/scenes/meta.json";
import { Cam, Dust, FPS, Glow, H, IH, IW, Pic, Plane, Sparkles, Vignette, W, WhipWrap, breath, easeOut, handheld, lerp } from "./lib";

type SceneProps = { dur: number };

/** Трёхслойная сцена: дорисованный фон (d<1), свет между слоями, персонаж (d>1) с «дыханием». */
const Layers: React.FC<{ id: string; cam: Cam; dBg?: number; dFg?: number; f: number; between?: React.ReactNode; onBg?: React.ReactNode; onFg?: React.ReactNode; fgStyle?: React.CSSProperties; breathAmp?: number; fgJitter?: { x: number; y: number; r?: number }; anchor?: { x: number; y: number; k: number } }> = ({
  id, cam, dBg = 0.82, dFg = 1.12, f, between, onBg, onFg, fgStyle, breathAmp = 0.007, fgJitter, anchor,
}) => {
  const b = breath(f, 2.8, breathAmp);
  const j = fgJitter ?? { x: 0, y: 0, r: 0 };
  // anchor: персонаж растёт быстрее фона вокруг точки опоры (ноги на линии стола) — параллакс без «съезжания»
  const anchorT = anchor ? `translate(${anchor.x * IW}px, ${anchor.y * IH}px) scale(${1 + anchor.k * (cam.z - 1)}) translate(${-anchor.x * IW}px, ${-anchor.y * IH}px)` : "";
  return (
    <>
      <Plane cam={cam} d={dBg}>
        <Pic name={`${id}-bg.jpg`} />
        {onBg}
      </Plane>
      {between}
      <Plane cam={cam} d={anchor ? dBg : dFg} clamp={anchor ? true : false}>
        <div style={{ position: "absolute", inset: 0, transformOrigin: "50% 100%", transform: `${anchorT} translate(${j.x}px, ${j.y}px) rotate(${j.r ?? 0}deg) scale(${b}, ${2 - 1 / b})`, ...fgStyle }}>
          <Pic name={`${id}-fg.webp`} />
        </div>
        {onFg}
      </Plane>
    </>
  );
};

/* ---------- 01: паника, 0.0–2.0 ---------- */
export const S01: React.FC<SceneProps> = ({ dur }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const z = lerp(f, 0, dur - 4, 1.05, 1.55, easeOut);
  const shake = handheld("s1", f, 9, 2.2, 0.6);
  const buzz = handheld("s1b", f, 5, 9, 0.35);
  const cam: Cam = { z, cx: lerp(f, 0, dur, 0.5, 0.53, easeOut), cy: lerp(f, 0, dur, 0.5, 0.36, easeOut), sx: shake.sx + buzz.sx, sy: shake.sy + buzz.sy, rot: shake.rot + buzz.rot };
  // вибрация: тот же ритм, что у звука (0.38 с жужжит / 0.18 с пауза)
  const on = t > 0.05 && ((t - 0.05) % 0.56) < 0.38;
  const vx = on ? Math.sin(f * 2.9) * 7 : 0;
  const vy = on ? Math.cos(f * 3.7) * 4 : 0;
  const flick = 0.55 + 0.25 * noise2D("fl", t * 7, 0) + (on ? 0.12 : 0);
  return (
    <WhipWrap f={f} dur={dur} outDir="x" id="w1">
      <AbsoluteFill style={{ background: "#05080d" }}>
        <Layers id="01" cam={cam} f={f} dBg={0.8} dFg={1.1}
          onFg={<>
            {/* телефон с ладонью дрожит отдельно (мягкая маска вокруг телефона) */}
            <div style={{ position: "absolute", inset: 0, transform: `translate(${vx}px, ${vy}px)`, WebkitMaskImage: "radial-gradient(ellipse 25% 19% at 24% 66%, #000 62%, transparent 100%)" }}>
              <Pic name="01-fg.webp" />
            </div>
            {/* голубой свет экрана, мерцает */}
            <Glow x={0.26} y={0.56} rx={420} ry={360} color="70,220,255" opacity={0.42 * flick} />
            <Glow x={0.42} y={0.42} rx={760} ry={640} color="40,170,230" opacity={0.22 * flick} />
          </>}
        />
        <Dust seed="d1" n={26} color="150,220,255" size={[3, 7]} opacity={0.55} />
        <Vignette strength={0.55} />
      </AbsoluteFill>
    </WhipWrap>
  );
};

/* ---------- 02: Азамат звонит, 2.0–5.0 ---------- */
export const S02: React.FC<SceneProps> = ({ dur }) => {
  const f = useCurrentFrame();
  const hh = handheld("s2", f, 18, 0.75, 1.0);
  const cam: Cam = { z: lerp(f, 0, dur, 1.1, 1.24), cx: lerp(f, 0, dur, 0.5, 0.47), cy: lerp(f, 0, dur, 0.47, 0.4), ...hh };
  const lamp = 0.6 + 0.15 * Math.sin(f / 7) + 0.1 * noise2D("l2", f / 20, 0);
  return (
    <WhipWrap f={f} dur={dur} inDir="x" id="w2">
      <AbsoluteFill style={{ background: "#1a0e06" }}>
        <Layers id="02" cam={cam} f={f}
          onBg={<Glow x={0.13} y={0.06} rx={520} ry={420} color="255,190,110" opacity={0.55 * lamp} />}
          onFg={<Glow x={0.62} y={0.12} rx={900} ry={600} color="255,170,90" opacity={0.12 * lamp} blend="soft-light" />}
        />
        <Dust seed="d2" n={34} area={[0, 0, W, H * 0.75]} />
        <Vignette />
      </AbsoluteFill>
    </WhipWrap>
  );
};

/* ---------- 03: список гостей сверху, 5.0–8.0 ---------- */
export const S03: React.FC<SceneProps> = ({ dur }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const cam: Cam = { z: lerp(f, 0, dur, 1.22, 1.45), cx: 0.5, cy: lerp(f, 0, dur, 0.5, 0.47), rot: lerp(f, 0, dur, -1.5, 4.5) };
  // листки и руки «дрожат»: мелкая высокочастотная дрожь слоя
  const jit = { x: noise2D("j3x", t * 13, 0) * 2.4, y: noise2D("j3y", 0, t * 13) * 2.4, r: noise2D("j3r", t * 10, 3) * 0.06 };
  return (
    <AbsoluteFill style={{ background: "#2a160a" }}>
      <Layers id="03" cam={cam} f={f} dBg={1} dFg={1} breathAmp={0} fgJitter={jit}
        onBg={<Glow x={0.5} y={0.02} rx={700} ry={520} color="255,200,120" opacity={0.45 + 0.1 * Math.sin(f / 6)} />}
      />
      <Dust seed="d3" n={30} />
      <Vignette strength={0.5} />
    </AbsoluteFill>
  );
};

/* ---------- 05: апа в дверях, 8.0–10.0 ---------- */
export const S05: React.FC<SceneProps> = ({ dur }) => {
  const f = useCurrentFrame();
  const punch = interpolate(f, [0, 4], [0.06, 0], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const cam: Cam = { z: lerp(f, 0, dur, 1.14, 1.36) + punch, cx: 0.5, cy: lerp(f, 0, dur, 0.56, 0.33), rot: lerp(f, 0, dur, 1.2, 0) };
  const pulse = 0.75 + 0.25 * Math.sin((f / FPS) * 2 * Math.PI * 1.1);
  return (
    <WhipWrap f={f} dur={dur} id="w5">
      <AbsoluteFill style={{ background: "#120904" }}>
        <Layers id="05" cam={cam} f={f} dBg={0.92} anchor={{ x: 0.5, y: 0.838, k: 0.22 }} breathAmp={0.005}
          onBg={<>
            {/* контровой свет из коридора — между фоном и мамой */}
            <Glow x={0.52} y={0.2} rx={520} ry={900} color="255,196,120" opacity={0.55 * pulse} />
            <Glow x={0.53} y={0.13} rx={260} ry={200} color="255,226,170" opacity={0.6 * pulse} />
          </>}
          fgStyle={{ filter: `drop-shadow(0 0 ${14 + 8 * pulse}px rgba(255,190,110,${0.55 * pulse}))` }}
        />
        <Dust seed="d5" n={30} area={[W * 0.2, 0, W * 0.6, H * 0.7]} color="255,214,150" />
        <Vignette strength={0.55} />
      </AbsoluteFill>
    </WhipWrap>
  );
};

/* ---------- 07: идея, 10.0–12.0 ---------- */
export const S07: React.FC<SceneProps> = ({ dur }) => {
  const f = useCurrentFrame();
  const cam: Cam = { z: lerp(f, 0, dur, 1.42, 1.06, easeOut), cx: 0.5, cy: lerp(f, 0, dur, 0.34, 0.5, easeOut) };
  const warm = lerp(f, 0, dur, 0.05, 1);
  return (
    <WhipWrap f={f} dur={dur} outDir="y" id="w7">
      <AbsoluteFill style={{ background: "#2a1608" }}>
        <Layers id="07" cam={cam} f={f}
          between={<div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse 60% 45% at 50% 32%, rgba(255,200,110,0.9), rgba(255,170,80,0) 70%)", mixBlendMode: "screen", opacity: 0.35 * warm }} />}
        />
        <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse 70% 55% at 50% 35%, rgba(255,196,110,1), rgba(255,150,60,0.2) 70%)", mixBlendMode: "soft-light", opacity: 0.65 * warm }} />
        <Sparkles seed="sp7" n={22} area={[90, 120, W - 180, H * 0.5]} />
        <Dust seed="d7" n={30} color="255,230,170" />
        <Vignette strength={0.35} />
      </AbsoluteFill>
    </WhipWrap>
  );
};

/* ---------- 08: телефон с приглашением, 12.0–17.5 ---------- */
type ScreenMeta = { corners: number[][]; radius: number };
const screen = (meta as unknown as Record<string, { screen?: ScreenMeta }>)["08"].screen as ScreenMeta;

/** Гомография прямоугольника (0,0)-(w,h) в 4 угла -> CSS matrix3d (corner-pin). */
function cornerPin(w: number, h: number, c: number[][]) {
  const src = [[0, 0], [w, 0], [w, h], [0, h]];
  const A: number[][] = [];
  const bb: number[] = [];
  for (let i = 0; i < 4; i++) {
    const [x, y] = src[i];
    const [u, v] = c[i];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); bb.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); bb.push(v);
  }
  // Гаусс
  const n = 8;
  for (let i = 0; i < n; i++) {
    let p = i;
    for (let r = i + 1; r < n; r++) if (Math.abs(A[r][i]) > Math.abs(A[p][i])) p = r;
    [A[i], A[p]] = [A[p], A[i]]; [bb[i], bb[p]] = [bb[p], bb[i]];
    for (let r = 0; r < n; r++) {
      if (r === i) continue;
      const k = A[r][i] / A[i][i];
      for (let col = i; col < n; col++) A[r][col] -= k * A[i][col];
      bb[r] -= k * bb[i];
    }
  }
  const [a, b, cc, d, e, f, g, hh] = bb.map((v, i) => v / A[i][i]);
  return `matrix3d(${a},${d},0,${g},${b},${e},0,${hh},0,0,1,0,${cc},${f},0,1)`;
}

const REC_RATE = 8 / 5.5; // 8 с записи в 5.5 с сцены

export const S08: React.FC<SceneProps> = ({ dur }) => {
  const f = useCurrentFrame();
  const c = screen.corners;
  const sw = Math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]);
  const sh = Math.hypot(c[3][0] - c[0][0], c[3][1] - c[0][1]);
  const scx = (c[0][0] + c[1][0] + c[2][0] + c[3][0]) / 4 / IW;
  const scy = (c[0][1] + c[1][1] + c[2][1] + c[3][1]) / 4 / IH;
  const z = interpolate(f, [0, 22, 132, dur], [1.04, 1.1, 2.3, 2.36], { easing: Easing.bezier(0.45, 0, 0.25, 1), extrapolateRight: "clamp" });
  const hh = handheld("s8", f, 6, 0.6, 0.3);
  const k = interpolate(z, [1.04, 2.3], [0, 1], { extrapolateRight: "clamp" });
  const cam: Cam = { z, cx: 0.5 + (scx - 0.5) * k, cy: 0.5 + (scy - 0.5) * k, sx: hh.sx * (1 - k * 0.7), sy: hh.sy * (1 - k * 0.7), rot: hh.rot * (1 - k) };
  const white = interpolate(f, [5, 14], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const glare = interpolate(f, [0, dur], [-0.6, 1.2]);
  return (
    <WhipWrap f={f} dur={dur} inDir="y" id="w8">
      <AbsoluteFill style={{ background: "#1c0f06" }}>
        <Plane cam={cam} d={1}>
          <Pic name="08-bg.jpg" />
          <Glow x={0.14} y={0.04} rx={360} ry={300} color="255,196,110" opacity={0.5 + 0.1 * Math.sin(f / 8)} />
          {/* запись экрана, натянутая перспективой на найденные 4 угла, со скруглением */}
          <div style={{ position: "absolute", left: 0, top: 0, width: sw, height: sh, transformOrigin: "0 0", transform: cornerPin(sw, sh, c), borderRadius: screen.radius * 0.92, overflow: "hidden", background: "#fff" }}>
            <OffthreadVideo src={staticFile("rec/invite-8s.mp4")} playbackRate={REC_RATE} muted style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 35%" }} />
            <div style={{ position: "absolute", inset: 0, background: "#fff", opacity: white }} />
            {/* стеклянный блик */}
            <div style={{ position: "absolute", inset: 0, background: `linear-gradient(115deg, rgba(255,255,255,0) ${glare * 100 - 18}%, rgba(255,255,255,0.16) ${glare * 100}%, rgba(255,255,255,0) ${glare * 100 + 18}%)` }} />
            <div style={{ position: "absolute", inset: 0, boxShadow: "inset 0 0 18px rgba(0,0,0,0.35)", borderRadius: "inherit" }} />
          </div>
        </Plane>
        <Dust seed="d8" n={28} opacity={0.6} />
        <Vignette strength={0.4} />
      </AbsoluteFill>
    </WhipWrap>
  );
};

/* ---------- Финал, 17.5–20.0 ---------- */
export const Final: React.FC<SceneProps> = () => {
  const f = useCurrentFrame();
  const pop = (start: number) => {
    const u = interpolate(f, [start, start + 9], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.back(2.2)) });
    return { opacity: interpolate(f, [start, start + 4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), transform: `translateY(${(1 - u) * 40}px) scale(${0.7 + 0.3 * u})` };
  };
  const zoom = interpolate(f, [0, 75], [1.18, 1.26]);
  const text: React.CSSProperties = { fontFamily: "InterX", color: "#fff", textAlign: "center", textShadow: "0 6px 18px rgba(40,15,0,0.55)" };
  return (
    <AbsoluteFill style={{ background: "#3a2010" }}>
      <AbsoluteFill style={{ transform: `scale(${zoom})`, filter: "blur(26px) saturate(1.15)" }}>
        <Img src={staticFile("scenes/08-bg.jpg")} style={{ width: W, height: H, objectFit: "cover" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(70,35,10,0.55), rgba(120,62,22,0.35) 45%, rgba(50,24,8,0.7))" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 40% at 50% 38%, rgba(255,200,120,0.35), transparent 70%)", mixBlendMode: "screen" }} />
      <Dust seed="df" n={40} color="255,225,160" />
      <Sparkles seed="spf" n={10} area={[140, 260, W - 280, 600]} start={4} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 360, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ ...pop(2), width: 440, height: 440, borderRadius: 70, overflow: "hidden", boxShadow: "0 24px 60px rgba(30,10,0,0.55), 0 0 0 4px rgba(255,230,180,0.35)" }}>
          <Img src={staticFile("brand/sakinah-day-logo.webp")} style={{ width: "100%", height: "100%", transform: "scale(1.18)" }} />
        </div>
        <div style={{ ...text, ...pop(8), marginTop: 64, fontWeight: 800, fontSize: 64, letterSpacing: -0.5 }}>WhatsApp аркылуу жазыңыз</div>
        <div style={{ ...pop(13), marginTop: 30, display: "flex", alignItems: "center", gap: 22, padding: "22px 44px", borderRadius: 999, background: "#1faa53", boxShadow: "0 14px 34px rgba(0,40,10,0.45)" }}>
          <svg width="62" height="62" viewBox="0 0 24 24"><path fill="#fff" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2c-1.6 0-3.1-.4-4.4-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.4.1-.7.3-.2.3-.9.9-.9 2.2s.9 2.5 1 2.7c.1.2 1.8 2.8 4.4 3.9 1.6.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z" /></svg>
          <span style={{ ...text, fontWeight: 900, fontSize: 70, letterSpacing: 0.5, textShadow: "none" }}>+996 998 08 38 28</span>
        </div>
        <div style={{ ...text, ...pop(18), marginTop: 40, fontWeight: 800, fontSize: 64, color: "#FFD84D", display: "flex", alignItems: "center", gap: 18 }}>
          <svg width="58" height="58" viewBox="0 0 24 24" fill="none" stroke="#FFD84D" strokeWidth="2.2"><rect x="3" y="3" width="18" height="18" rx="5" /><circle cx="12" cy="12" r="4.2" /><circle cx="17.3" cy="6.7" r="0.9" fill="#FFD84D" stroke="none" /></svg>
          @sakinah.day
        </div>
      </div>
      <Vignette strength={0.35} />
    </AbsoluteFill>
  );
};
