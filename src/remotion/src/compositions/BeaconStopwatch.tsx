import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Theme } from "../components/Theme";

export const BeaconStopwatch: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Entrance spring
  const scale = spring({
    frame,
    fps,
    config: { damping: 14, mass: 0.7, stiffness: 150 },
  });

  // Calculate elapsed timer counting up to 00:20:00
  // Target: 20 minutes (00:20:00.00)
  // Let timer ramp rapidly from 00:00 to 00:20 over 45 frames (1.5s) then lock
  const progress = Math.min(1, frame / 45);
  // Ease out cubic
  const easeOut = 1 - Math.pow(1 - progress, 3);
  const currentTotalSeconds = easeOut * 1200; // 1200s = 20 mins
  const minutes = Math.floor(currentTotalSeconds / 60);
  const seconds = Math.floor(currentTotalSeconds % 60);
  const centis = Math.floor((currentTotalSeconds - Math.floor(currentTotalSeconds)) * 100);

  const minStr = String(minutes).padStart(2, "0");
  const secStr = String(seconds).padStart(2, "0");
  const centiStr = String(centis).padStart(2, "0");

  const pulse = progress === 1 && Math.floor(frame / 6) % 2 === 0;

  return (
    <div
      style={{
        width: 1080,
        height: 1920,
        position: "relative",
        background: "transparent",
      }}
    >
      {/* Placed at top third (Y = 220) */}
      <div
        style={{
          position: "absolute",
          top: 220,
          left: 120,
          right: 120,
          display: "flex",
          justifyContent: "center",
          transform: `scale(${scale})`,
          transformOrigin: "center center",
        }}
      >
        <div
          style={{
            background: "rgba(9, 10, 14, 0.90)",
            backdropFilter: "blur(24px)",
            border: "1px solid rgba(255, 59, 48, 0.45)",
            boxShadow: "0 24px 60px -15px rgba(0, 0, 0, 0.85), 0 0 25px rgba(255, 59, 48, 0.35)",
            borderRadius: 24,
            padding: "20px 32px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 12,
            minWidth: 540,
          }}
        >
          {/* Header row: Champion badge + distance */}
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              width: "100%",
            }}
          >
            <div
              style={{
                background: "#FF3B30",
                color: "#FFFFFF",
                fontFamily: Theme.fonts.mono,
                fontSize: 12,
                fontWeight: 900,
                padding: "3px 10px",
                borderRadius: 6,
                letterSpacing: "0.10em",
                textTransform: "uppercase",
              }}
            >
              1ST PLACE FINISHER
            </div>
            <div
              style={{
                fontFamily: Theme.fonts.mono,
                fontSize: 12,
                color: "rgba(255, 255, 255, 0.65)",
                letterSpacing: "0.12em",
                fontWeight: 700,
              }}
            >
              APEX 5K NIGHT RUN
            </div>
          </div>

          {/* Tabular Stopwatch Numeric Counter */}
          <div
            style={{
              display: "flex",
              alignItems: "baseline",
              gap: 4,
              fontFamily: Theme.fonts.mono,
              fontVariantNumeric: "tabular-nums",
              color: "#FFFFFF",
            }}
          >
            <span
              style={{
                fontSize: 64,
                fontWeight: 900,
                letterSpacing: "-0.03em",
                color: progress === 1 ? "#FF3B30" : "#FFFFFF",
                textShadow: progress === 1 ? "0 0 20px rgba(255, 59, 48, 0.8)" : "none",
              }}
            >
              00:{minStr}:{secStr}
            </span>
            <span
              style={{
                fontSize: 32,
                fontWeight: 700,
                color: progress === 1 ? "rgba(255, 59, 48, 0.7)" : Theme.colors.textMuted,
              }}
            >
              .{centiStr}
            </span>
          </div>

          {/* Subtitle / Telemetry tag */}
          <div
            style={{
              fontFamily: Theme.fonts.mono,
              fontSize: 13,
              fontWeight: 700,
              color: "#CBD5E1",
              letterSpacing: "0.10em",
              textTransform: "uppercase",
              display: "flex",
              alignItems: "center",
              gap: 8,
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: pulse ? "#FF3B30" : "#10B981",
              }}
            />
            OFFICIAL TIME: 20 MINUTES FLAT
          </div>
        </div>
      </div>
    </div>
  );
};
