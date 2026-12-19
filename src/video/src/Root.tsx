import React from "react";
import { Composition } from "remotion";
import { SakinahAd, adSchemaDefaults } from "./SakinahAd";

export const Root: React.FC = () => (
  <Composition
    id="SakinahAd"
    component={SakinahAd}
    durationInFrames={600}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={adSchemaDefaults}
  />
);
