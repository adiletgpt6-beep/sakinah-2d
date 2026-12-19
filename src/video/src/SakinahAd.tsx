import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { Caption, fontFace } from "./Caption";
import { Flash } from "./lib";
import { Final, S01, S02, S03, S05, S07, S08 } from "./Scenes";

// Монтажный лист (кадры при 30 fps)
const CUTS = [
  { id: "01", from: 0, dur: 60, C: S01, sub: "Тойго 3 күн калды" },
  { id: "02", from: 60, dur: 90, C: S02, sub: "Ресторан: “Канча стол коёбуз?”" },
  { id: "03", from: 150, dur: 90, C: S03, sub: "Ким келет? Ким келбейт?" },
  { id: "05", from: 240, dur: 60, C: S05, sub: "Баарына чалдыңарбы?!" },
  { id: "07", from: 300, dur: 60, C: S07, sub: "Токто... бир идея бар!" },
  { id: "08", from: 360, dur: 165, C: S08, sub: "Коноктор өздөрү белгилейт" },
  { id: "final", from: 525, dur: 75, C: Final, sub: "" },
];

export const adSchemaDefaults = {
  /** Музыка — отдельной дорожкой: положите файл в public/music/ и укажите имя (например "music/track.mp3"). */
  music: "" as string,
  musicVolume: 0.25,
  sfx: true,
  /** Озвучка ElevenLabs (assets/sfx/vo-track.wav, собирается src/audio/make_vo.py). */
  vo: true,
};

export const SakinahAd: React.FC<typeof adSchemaDefaults> = ({ music, musicVolume, sfx, vo }) => (
  <AbsoluteFill style={{ background: "#000" }}>
    <style>{fontFace}</style>
    {CUTS.map(({ id, from, dur, C }) => (
      <Sequence key={id} from={from} durationInFrames={dur} name={id}>
        <C dur={dur} />
      </Sequence>
    ))}
    {/* резкие переходы: вспышки (whip-pan встроены в сцены) */}
    <Flash at={150} />
    <Flash at={300} color="255,236,190" />
    <Flash at={525} color="255,244,220" after={9} />
    {CUTS.filter((c) => c.sub).map((c) => (
      <Caption key={c.id} text={c.sub} from={c.from + 4} to={c.from + c.dur} />
    ))}
    {sfx ? <Audio src={staticFile("sfx/sfx-track.wav")} volume={vo ? 0.55 : 1} /> : null}
    {vo ? <Audio src={staticFile("sfx/vo-track.wav")} /> : null}
    {music ? <Audio src={staticFile(music)} volume={musicVolume} /> : null}
  </AbsoluteFill>
);
