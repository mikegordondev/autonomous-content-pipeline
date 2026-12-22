import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Theme } from "../components/Theme";

export const BeaconReviewSticker: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Entrance spring for main container
  const containerScale = spring({
    frame,
    fps,
    config: { damping: 14, mass: 0.8, stiffness: 140 },
  });

  const containerOpacity = Math.min(1, frame / 6);

  // 5 gold stars flying dynamically into place
  // Each star has staggered delay, scaling with overshoot and slight rotation
  const stars = [0, 1, 2, 3, 4].map((index) => {
    const starSpring = spring({
      frame: Math.max(0, frame - 10 - index * 4),
      fps,
      config: { damping: 11, mass: 0.4, stiffness: 220 },
    });
    const rotation = (1 - Math.min(1, starSpring)) * (index % 2 === 0 ? 45 : -45);
    return { scale: starSpring, rotation };
  });

  // Badge pill entrance
  const badgeScale = spring({
    frame: Math.max(0, frame - 32),
    fps,
    config: { damping: 12, mass: 0.5, stiffness: 180 },
  });

  return (
    <div
      style={{
        width: 1080,
        height: 1920,
        position: "relative",
        background: "transparent",
      }}
    >
      {/* Positioned upper-middle / top-third to leave center and lower third clear for participants */}
      <div
        style={{
          position: "absolute",
          top: 240,
          left: 100,
          right: 100,
          display: "flex",
          justifyContent: "center",
          opacity: containerOpacity,
          transform: `scale(${containerScale})`,
          transformOrigin: "center center",
        }}
      >
        <div
          style={{
            background: "rgba(10, 12, 18, 0.88)",
            backdropFilter: "blur(20px)",
            border: "1px solid rgba(255, 215, 0, 0.35)",
            boxShadow: "0 20px 50px -10px rgba(0, 0, 0, 0.8), 0 0 30px rgba(255, 215, 0, 0.15)",
            borderRadius: 28,
            padding: "24px 36px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 16,
            maxWidth: 680,
          }}
        >
          {/* Header Row: Client Tag + Verified Icon */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              width: "100%",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <div
                style={{
                  width: 10,
                  height: 10,
                  borderRadius: "50%",
                  background: "#FFD700",
                  boxShadow: "0 0 10px #FFD700",
                }}
              />
              <span
                style={{
                  fontFamily: Theme.fonts.mono,
                  fontSize: 13,
                  fontWeight: 800,
                  color: "#FFD700",
                  letterSpacing: "0.14em",
                  textTransform: "uppercase",
                }}
              >
                LIVE EVENT REVIEW
              </span>
            </div>
            <span
              style={{
                fontFamily: Theme.fonts.mono,
                fontSize: 12,
                color: "rgba(255, 255, 255, 0.6)",
                letterSpacing: "0.08em",
              }}
            >
              APEX 5K NIGHT RUN
            </span>
          </div>

          {/* Dynamic Flying Stars Row */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "6px 0",
            }}
          >
            {stars.map((star, idx) => (
              <div
                key={idx}
                style={{
                  transform: `scale(${star.scale}) rotate(${star.rotation}deg)`,
                  transformOrigin: "center center",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <svg
                  width={44}
                  height={44}
                  viewBox="0 0 24 24"
                  fill="#FFD700"
                  style={{
                    filter: "drop-shadow(0 0 12px rgba(255, 215, 0, 0.6))",
                  }}
                >
                  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
                </svg>
              </div>
            ))}
          </div>

          {/* Quote Text */}
          <div
            style={{
              fontFamily: Theme.fonts.display,
              fontSize: 28,
              fontWeight: 800,
              color: "#FFFFFF",
              textAlign: "center",
              letterSpacing: "-0.02em",
              lineHeight: 1.25,
            }}
          >
            "Love him, he's so cooperative... Ah love my picture!"
          </div>

          {/* Bottom Verified Badge Pill */}
          <div
            style={{
              transform: `scale(${badgeScale})`,
              transformOrigin: "center center",
              background: "rgba(255, 215, 0, 0.15)",
              border: "1px solid rgba(255, 215, 0, 0.4)",
              borderRadius: 20,
              padding: "6px 16px",
              display: "flex",
              alignItems: "center",
              gap: 8,
            }}
          >
            <span style={{ fontSize: 13, color: "#FFD700" }}>★</span>
            <span
              style={{
                fontFamily: Theme.fonts.mono,
                fontSize: 12,
                fontWeight: 700,
                color: "#FFD700",
                letterSpacing: "0.08em",
                textTransform: "uppercase",
              }}
            >
              10/10 Roamer Booth Experience
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
