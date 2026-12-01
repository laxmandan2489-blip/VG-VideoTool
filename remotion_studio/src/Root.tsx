import React from "react";
import { Composition } from "remotion";
import { DocumentaryBeat } from "./DocumentaryBeat";
import { DynamicScene, DynamicSceneProps } from "./DynamicScene";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="DocumentaryBeat"
        component={DocumentaryBeat}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          kind: "news_highlight",
          source: "THE VIRAL GYAAN",
          headline: "Documentary Mode Active",
          highlight: "Documentary Mode",
        }}
      />
      <Composition
        id="DynamicScene"
        component={DynamicScene}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        calculateMetadata={({ props }) => {
          const p = (props || {}) as DynamicSceneProps;
          return {
            durationInFrames: Math.max(30, Number(p.durationInFrames) || 90),
            width: Number(p.width) || 1080,
            height: Number(p.height) || 1920,
            fps: Number(p.fps) || 30,
          };
        }}
        defaultProps={{
          mode: "evidence_board",
          stage: "dark_cinema",
          source: "THE VIRAL GYAAN",
          headline: "Dynamic Scene Engine Active",
          highlight: "Dynamic Scene",
        }}
      />
    </>
  );
};
