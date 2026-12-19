import React from "react";
import { Easing, Img, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import { noise2D } from "@remotion/noise";

export const W = 1080;
export const H = 1920;
export const FPS = 30;
// Подготовленные иллюстрации: 941x1672 -> x2 = 1882x3344 (src/prep/prepare_scenes.py)
export const IW = 1882;
export const IH = 3344;
export const K = Math.max(W / IW, H / IH); // масштаб «cover»

export type Cam = {
  z: number; // наезд относительно cover (1 = картинка целиком)
  cx: number; // точка картинки (0..1), стоящая в центре кадра
  cy: number;
  rot?: number; // градусы
  sx?: number; // экранный сдвиг (тряска), px
  sy?: number;
};

export const ease = Easing.bezier(0.33, 0, 0.2, 1);
export const easeOut = Easing.bezier(0.1, 0.7, 0.2, 1);
export const lerp = (f: number, a: number, b: number, from: number, to: number, e = ease) =>
  interpolate(f, [a, b], [from, to], { easing: e, extrapolateLeft: "clamp", extrapolateRight: "clamp" });

/** Трансформация слоя глубины d: d<1 — дальний план (двигается меньше), d>1 — ближний. */
export function layerTransform(cam: Cam, d: number, clamp = true) {
  const z = 1 + (cam.z - 1) * d;
  let cx = 0.5 + (cam.cx - 0.5) * d;
  let cy = 0.5 + (cam.cy - 0.5) * d;
  if (clamp) {
    // окно кадра в нормированных координатах картинки
    const hw = W / (IW * K * z) / 2;
    const hh = H / (IH * K * z) / 2;
    cx = Math.min(Math.max(cx, hw), 1 - hw);
    cy = Math.min(Math.max(cy, hh), 1 - hh);
  }
  const s = K * z;
  return `translate(${W / 2 + (cam.sx ?? 0) * d}px, ${H / 2 + (cam.sy ?? 0) * d}px) rotate(${cam.rot ?? 0}deg) scale(${s}) translate(${-cx * IW}px, ${-cy * IH}px)`;
}

/** Слой размером с подготовленную картинку, в её родных координатах. */
export const Plane: React.FC<{ cam: Cam; d: number; clamp?: boolean; style?: React.CSSProperties; children: React.ReactNode }> = ({ cam, d, clamp = true, style, children }) => (
  <div style={{ position: "absolute", left: 0, top: 0, width: IW, height: IH, transformOrigin: "0 0", transform: layerTransform(cam, d, clamp), ...style }}>
    {children}
  </div>
);

export const Pic: React.FC<{ name: string; style?: React.CSSProperties }> = ({ name, style }) => (
  <Img src={staticFile(`scenes/${name}`)} style={{ position: "absolute", left: 0, top: 0, width: IW, height: IH, ...style }} />
);

/** Ручная камера / тряска на шуме Перлина. */
export function handheld(seed: string, f: number, amp: number, freq: number, rotAmp = 0) {
  const t = f / FPS;
  return {
    sx: noise2D(seed + "x", t * freq, 0) * amp + noise2D(seed + "x2", t * freq * 3.1, 1) * amp * 0.25,
    sy: noise2D(seed + "y", 0, t * freq) * amp * 0.75 + noise2D(seed + "y2", 2, t * freq * 2.7) * amp * 0.2,
    rot: noise2D(seed + "r", t * freq * 0.8, 5) * rotAmp,
  };
}

/** Лёгкое «дыхание» персонажа: масштаб от низа кадра. */
export const breath = (f: number, period = 2.8, amp = 0.007) => 1 + amp * Math.sin((2 * Math.PI * f) / (FPS * period));

/** Пыль/частицы в свете (экранные координаты). */
export const Dust: React.FC<{ seed: string; n?: number; color?: string; area?: [number, number, number, number]; size?: [number, number]; speed?: number; opacity?: number }> = ({
  seed, n = 36, color = "255,226,170", area = [0, 0, W, H], size = [3, 9], speed = 1, opacity = 0.8,
}) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const [ax, ay, aw, ah] = area;
  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", mixBlendMode: "screen" }}>
      {Array.from({ length: n }).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const s = size[0] + r("s") * (size[1] - size[0]);
        const depth = 0.4 + r("d") * 0.9;
        const x = ax + ((((r("x") * aw + noise2D(`${seed}${i}`, t * 0.25, 0) * 60 * depth + t * 14 * speed * depth) % aw) + aw) % aw);
        const y = ay + (((r("y") * ah - t * 38 * speed * depth) % ah) + ah) % ah;
        const tw = 0.45 + 0.55 * Math.max(0, Math.sin(t * (1.5 + r("f") * 3) + r("p") * 6.28));
        return (
          <div key={i} style={{
            position: "absolute", left: x, top: y, width: s, height: s, borderRadius: "50%",
            background: `radial-gradient(circle, rgba(${color},${opacity * tw}) 0%, rgba(${color},${0.35 * opacity * tw}) 45%, rgba(${color},0) 72%)`,
            filter: depth < 0.7 ? "blur(1.5px)" : undefined,
            transform: `scale(${0.7 + depth * 0.6})`,
          }} />
        );
      })}
    </div>
  );
};

/** Блёстки-звёздочки. */
export const Sparkles: React.FC<{ seed: string; n?: number; area: [number, number, number, number]; start?: number; color?: string }> = ({ seed, n = 18, area, start = 0, color = "255,236,180" }) => {
  const f = useCurrentFrame() - start;
  const [ax, ay, aw, ah] = area;
  return (
    <div style={{ position: "absolute", inset: 0, mixBlendMode: "screen", pointerEvents: "none" }}>
      {Array.from({ length: n }).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const born = r("b") * 40;
        const life = 18 + r("l") * 22;
        const u = (f - born) / life;
        if (u < 0 || u > 1) return null;
        const a = Math.sin(Math.PI * u);
        const s = (26 + r("s") * 46) * (0.4 + 0.6 * a);
        const x = ax + r("x") * aw;
        const y = ay + r("y") * ah - u * 30;
        return (
          <div key={i} style={{ position: "absolute", left: x - s / 2, top: y - s / 2, width: s, height: s, opacity: a, transform: `rotate(${r("r") * 45 + u * 40}deg)` }}>
            <div style={{ position: "absolute", left: "47%", top: 0, width: "6%", height: "100%", borderRadius: 99, background: `linear-gradient(transparent, rgba(${color},1), transparent)` }} />
            <div style={{ position: "absolute", top: "47%", left: 0, height: "6%", width: "100%", borderRadius: 99, background: `linear-gradient(90deg, transparent, rgba(${color},1), transparent)` }} />
            <div style={{ position: "absolute", left: "30%", top: "30%", width: "40%", height: "40%", borderRadius: "50%", background: `radial-gradient(circle, rgba(255,255,255,0.95), rgba(${color},0.4) 40%, transparent 70%)` }} />
          </div>
        );
      })}
    </div>
  );
};

/** Мягкий световой блик в координатах картинки. */
export const Glow: React.FC<{ x: number; y: number; rx: number; ry: number; color: string; opacity: number; blend?: React.CSSProperties["mixBlendMode"] }> = ({ x, y, rx, ry, color, opacity, blend = "screen" }) => (
  <div style={{
    position: "absolute", left: x * IW - rx, top: y * IH - ry, width: rx * 2, height: ry * 2, borderRadius: "50%",
    background: `radial-gradient(closest-side, rgba(${color},1), rgba(${color},0.45) 45%, rgba(${color},0) 100%)`,
    opacity, mixBlendMode: blend, pointerEvents: "none",
  }} />
);

/** Мягкая виньетка в экранных координатах. */
export const Vignette: React.FC<{ strength?: number }> = ({ strength = 0.45 }) => (
  <div style={{ position: "absolute", inset: 0, pointerEvents: "none", background: `radial-gradient(ellipse 75% 60% at 50% 45%, rgba(0,0,0,0) 55%, rgba(10,5,0,${strength}) 100%)` }} />
);

/** Переходы. */
export function whip(f: number, dur: number, n = 5) {
  // >0 — уход (последние n кадров), <0 — вход (первые n кадров): -1..1
  if (f >= dur - n) return (f - (dur - n) + 1) / n;
  if (f < n) return -(1 - (f + 1) / (n + 1));
  return 0;
}

export const WhipWrap: React.FC<{ f: number; dur: number; inDir?: "x" | "y" | null; outDir?: "x" | "y" | null; id: string; children: React.ReactNode }> = ({ f, dur, inDir, outDir, id, children }) => {
  const n = 5;
  // сдвиг не больше запаса от масштаба — края кадра не открываются
  let tx = 0, ty = 0, blur = 0, sc = 1;
  if (outDir && f >= dur - n) {
    const u = Easing.in(Easing.cubic)((f - (dur - n) + 1) / n);
    blur = 80 * u; sc = 1 + 0.36 * u;
    if (outDir === "x") tx = -W * 0.17 * u; else ty = -H * 0.17 * u;
  } else if (inDir && f < n) {
    const u = 1 - Easing.out(Easing.cubic)((f + 1) / (n + 1));
    blur = 80 * u; sc = 1 + 0.36 * u;
    if (inDir === "x") tx = W * 0.17 * u; else ty = H * 0.17 * u;
  }
  const dirX = (outDir && f >= dur - n ? outDir : inDir) === "x";
  return (
    <div style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      <svg width="0" height="0" style={{ position: "absolute" }}>
        <filter id={id} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation={dirX ? `${blur} 0` : `0 ${blur}`} edgeMode="duplicate" />
        </filter>
      </svg>
      <div style={{ position: "absolute", inset: 0, transform: `translate(${tx}px, ${ty}px) scale(${sc})`, filter: blur > 0.5 ? `url(#${id})` : undefined }}>{children}</div>
    </div>
  );
};

export const Flash: React.FC<{ at: number; color?: string; before?: number; after?: number; peak?: number }> = ({ at, color = "255,255,255", before = 2, after = 7, peak = 1 }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [at - before, at, at + after], [0, peak, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.quad) });
  if (o <= 0) return null;
  return <div style={{ position: "absolute", inset: 0, background: `rgb(${color})`, opacity: o, pointerEvents: "none" }} />;
};
