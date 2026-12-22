import { loadFont as loadJetBrainsMono } from "@remotion/google-fonts/JetBrainsMono";
import { loadFont as loadSpaceGrotesk } from "@remotion/google-fonts/SpaceGrotesk";

// Load authoritative typography stacks
export const jetBrainsMono = loadJetBrainsMono();
export const spaceGrotesk = loadSpaceGrotesk();

export const Theme = {
  fonts: {
    display: spaceGrotesk.fontFamily,
    mono: jetBrainsMono.fontFamily,
    sans: "system-ui, -apple-system, sans-serif",
  },
  colors: {
    // Substrate & Chassis (Matte Carbon & Deep Obsidian - No generic blue/purple slop)
    chassisOuter: "#090A0E",
    chassisInner: "#0D0F15",
    chassisSubtle: "#13161F",
    
    // Technical Structural Hairlines & Borders
    borderHairline: "rgba(255, 255, 255, 0.08)",
    borderMedium: "rgba(255, 255, 255, 0.14)",
    borderHighlight: "rgba(255, 255, 255, 0.22)",
    divider: "rgba(255, 255, 255, 0.06)",
    
    // Typographic Hierarchy (Swiss contrast)
    textPrimary: "#F8FAFC",       // Titanium white
    textWhite: "#F8FAFC",         // Legacy alias for textPrimary
    cardBg: "#0D0F15",            // Legacy alias for chassisInner
    textSecondary: "#CBD5E1",     // Clean muted silver
    textMuted: "#64748B",         // Technical metadata gray
    textFaint: "#475569",         // Sub-telemetry timestamp gray
    
    // Singular High-Voltage Accents (Restrained, context-driven)
    vermillion: "#FF3B30",        // Precision Hazard / Tariff Shock
    vermillionDim: "rgba(255, 59, 48, 0.15)",
    vermillionGlow: "rgba(255, 59, 48, 0.35)",
    
    amber: "#F59E0B",             // Energy / Sunlight / Fuel Warning
    amberDim: "rgba(245, 158, 11, 0.15)",
    amberGlow: "rgba(245, 158, 11, 0.30)",
    
    cyanTelemetry: "#0EA5E9",      // Technical Baseline / Grid Reference
    cyanDim: "rgba(14, 165, 233, 0.15)",
    cyanGlow: "rgba(14, 165, 233, 0.30)",
    
    emerald: "#10B981",           // Financial Payback / Solar Autonomy
    emeraldDim: "rgba(16, 185, 129, 0.15)",
    emeraldGlow: "rgba(16, 185, 129, 0.30)",

    // Legacy accent & border aliases for earlier compositions
    cyan: "#0EA5E9",
    gold: "#F59E0B",
    rose: "#FF3B30",
    borderAmber: "rgba(245, 158, 11, 0.30)",
    borderCyan: "rgba(14, 165, 233, 0.30)",
    borderEmerald: "rgba(16, 185, 129, 0.30)",
    borderRose: "rgba(255, 59, 48, 0.30)",
  },
  shadows: {
    // Physical machined depth with subtle ambient diffusion (no muddy drop-shadows)
    chassis: "0 24px 60px -15px rgba(0, 0, 0, 0.85), 0 0 1px 1px rgba(255, 255, 255, 0.08)",
    subtleInner: "inset 0 1px 1px rgba(255, 255, 255, 0.12)",
    vermillionImpact: "0 10px 30px -5px rgba(255, 59, 48, 0.35)",
    glowVermillion: "0 0 25px rgba(255, 59, 48, 0.40)",
    glowEmerald: "0 0 25px rgba(16, 185, 129, 0.40)",
  },
  springs: {
    // Kinematic springs tuned for physical mass and tactile feedback
    heavy: { damping: 18, mass: 1.0, stiffness: 100 },      // Heavy structural panels
    snappy: { damping: 14, mass: 0.6, stiffness: 140 },     // Data cards & text reveals
    tactile: { damping: 10, mass: 0.35, stiffness: 190 },   // Numeric ticks, checkmarks, LED blinks
    bouncy: { damping: 12, mass: 0.7, stiffness: 160 },     // Legacy alias for expressive spring entrance
  }
};
