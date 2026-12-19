import React from "react";
import { interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export const fontFace = `
@font-face { font-family: "InterX"; src: url("${staticFile("fonts/InterDisplay-ExtraBold.otf")}") format("opentype"); font-weight: 800; }
@font-face { font-family: "InterX"; src: url("${staticFile("fonts/InterDisplay-Black.otf")}") format("opentype"); font-weight: 900; }
@font-face { font-family: "InterX"; src: url("${staticFile("fonts/InterDisplay-SemiBold.otf")}") format("opentype"); font-weight: 600; }
`;

/** Делит фразу на группы по 1–2 слова (короткие слова прилипают к соседу). */
function groups(text: string) {
  const words = text.split(" ");
  const out: string[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    const next = words[i + 1];
    if (next && (w.length <= 4 || next.length <= 3) && w.length + next.length <= 12) {
      out.push(`${w} ${next}`);
      i++;
    } else out.push(w);
  }
  return out;
}

/**
 * Субтитр: жёлтый #FFD84D, тёмная обводка и тень, нижняя треть, но выше зоны интерфейса Reels:
 * низ блока на 73% высоты кадра (не ниже 75%). Слова появляются по 1–2 с «подпрыгиванием».
 */
export const Caption: React.FC<{ text: string; from: number; to: number; gap?: number }> = ({ text, from, to, gap = 6 }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  if (frame < from || frame >= to) return null;
  const g = groups(text);
  const f = frame - from;
  const bottom = height * (1 - 0.73);
  const style: React.CSSProperties = {
    fontFamily: "InterX", fontWeight: 900, fontSize: 84, lineHeight: 1.12, letterSpacing: -0.5,
    textAlign: "center", whiteSpace: "pre-wrap",
  };
  return (
    <div style={{ position: "absolute", left: 60, right: 60, bottom, display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "flex-end", columnGap: 22, rowGap: 4 }}>
      {g.map((w, i) => {
        const lf = f - i * gap;
        if (lf < 0) return <span key={i} style={{ ...style, visibility: "hidden" }}>{w}</span>;
        const s = spring({ frame: lf, fps, config: { damping: 9, stiffness: 220, mass: 0.6 } });
        const y = interpolate(s, [0, 1], [34, 0]);
        const sc = interpolate(s, [0, 1], [0.55, 1]);
        const o = interpolate(lf, [0, 2], [0, 1], { extrapolateRight: "clamp" });
        return (
          <span key={i} style={{ position: "relative", display: "inline-block", transform: `translateY(${y}px) scale(${sc})`, opacity: o, transformOrigin: "50% 90%" }}>
            {/* тень + обводка отдельным слоем под заливкой */}
            <span aria-hidden style={{ ...style, position: "absolute", left: 0, top: 0, color: "transparent", WebkitTextStroke: "16px #1a0f06", textShadow: "0 10px 22px rgba(0,0,0,0.6), 0 2px 4px rgba(0,0,0,0.5)" }}>{w}</span>
            <span style={{ ...style, position: "relative", color: "#FFD84D", WebkitTextStroke: "2px #1a0f06" }}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};
