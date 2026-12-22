import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Theme } from "../components/Theme";
import { SpringCard } from "../components/SpringCard";

export const PrintHeader: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const scale = spring({ frame: Math.max(0, frame - 5), fps, config: Theme.springs.bouncy });

  return (
    <div style={{ width: 1080, height: 1920, position: "relative", display: "flex", justifyContent: "center" }}>
      <div style={{ position: "absolute", top: 120, width: 940 }}>
        <SpringCard delay={0} tiltX={2} tiltY={0} borderColor={Theme.colors.borderAmber} style={{ padding: "24px 32px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ transform: `scale(${scale})`, background: Theme.colors.amber, padding: "8px 16px", borderRadius: 8, fontSize: 20, fontWeight: 800, color: "#000" }}>
              SIGNAL EVENT TECH
            </div>
            <div style={{ color: Theme.colors.textMuted, fontSize: 18, fontWeight: 600, letterSpacing: "0.05em" }}>
              SYS_ID // INSTA-PRINT-01
            </div>
          </div>
          <h1 style={{ fontSize: 44, fontWeight: 900, margin: "16px 0 0 0", color: "#FFF" }}>THE INSTA-PRINT BOOTH</h1>
        </SpringCard>
      </div>
    </div>
  );
};

export const PrintSpeedBadge: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = spring({ frame: Math.max(0, frame - 5), fps, config: Theme.springs.snappy });

  return (
    <div style={{ width: 1080, height: 1920, position: "relative", display: "flex", justifyContent: "center" }}>
      <div style={{ position: "absolute", bottom: 400, width: 800 }}>
        <SpringCard delay={0} tiltX={-2} tiltY={0} glowColor="rgba(245, 158, 11, 0.2)" borderColor={Theme.colors.borderAmber} style={{ padding: "28px 32px" }}>
          <h2 style={{ fontSize: 32, fontWeight: 800, color: Theme.colors.amber, margin: "0 0 12px 0" }}>SUB-12-SECOND PRINTING</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 24, fontWeight: 700, color: "#FFF" }}>
            <span style={{ transform: `scale(${scale})`, display: "inline-block" }}>?</span>
            <span>DYE-SUB TECHNOLOGY</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 24, fontWeight: 700, color: "#FFF", marginTop: 8 }}>
            <span style={{ transform: `scale(${scale})`, display: "inline-block" }}>?</span>
            <span>ZERO DRY TIME</span>
          </div>
        </SpringCard>
      </div>
    </div>
  );
};

export const PrintKeepsakeBadge: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = spring({ frame: Math.max(0, frame - 5), fps, config: Theme.springs.snappy });

  return (
    <div style={{ width: 1080, height: 1920, position: "relative", display: "flex", justifyContent: "center" }}>
      <div style={{ position: "absolute", bottom: 400, width: 800 }}>
        <SpringCard delay={0} tiltX={2} tiltY={0} glowColor="rgba(0, 242, 254, 0.2)" borderColor={Theme.colors.borderCyan} style={{ padding: "28px 32px" }}>
          <h2 style={{ fontSize: 32, fontWeight: 800, color: Theme.colors.cyan, margin: "0 0 12px 0" }}>TANGIBLE PHYSICAL KEEPSAKES</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 24, fontWeight: 700, color: "#FFF" }}>
            <span style={{ transform: `scale(${scale})`, display: "inline-block", color: Theme.colors.cyan }}>?</span>
            <span>CUSTOM BRANDED STRIPS</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 24, fontWeight: 700, color: "#FFF", marginTop: 8 }}>
            <span style={{ transform: `scale(${scale})`, display: "inline-block", color: Theme.colors.cyan }}>?</span>
            <span>MAGNETIC BACKINGS</span>
          </div>
        </SpringCard>
      </div>
    </div>
  );
};

export const PrintCTABadge: React.FC = () => {
  return (
    <div style={{ width: 1080, height: 1920, position: "relative", display: "flex", justifyContent: "center", alignItems: "center" }}>
      <SpringCard delay={0} tiltX={0} tiltY={0} glowColor="rgba(245, 158, 11, 0.4)" borderColor={Theme.colors.amber} style={{ padding: "40px", textAlign: "center" }}>
        <h2 style={{ fontSize: 40, fontWeight: 900, color: "#FFF", margin: "0 0 16px 0" }}>ELEVATE YOUR EVENT</h2>
        <div style={{ fontSize: 28, fontWeight: 700, color: Theme.colors.amber }}>
          DM TO BOOK FOR WEDDINGS & CORPORATE EVENTS
        </div>
      </SpringCard>
    </div>
  );
};
