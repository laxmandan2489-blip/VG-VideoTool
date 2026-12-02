import React from "react";
import { AbsoluteFill, Img, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export interface BeatProps {
  kind?:
    | "news_highlight"
    | "stat_slam"
    | "cutout_3d"
    | "timeline_3d"
    | "year_roll"
    | "shock_frame"
    | "map_netflix"
    | "photo_vintage";
  source?: string;
  headline?: string;
  highlight?: string;
  value?: string;
  label?: string;
  sub?: string;
  stamp?: string;
  dateStr?: string;
  imageUrl?: string;
  placeFrom?: string;
  placeTo?: string;
  durationInFrames?: number;
}

const DigitColumn: React.FC<{ target: string; frame: number; fps: number; delay: number }> = ({
  target,
  frame,
  fps,
  delay,
}) => {
  const isNum = /^[0-9]$/.test(target);
  if (!isNum) {
    return <span style={{ display: "inline-block", padding: "0 4px" }}>{target}</span>;
  }
  const d = Number(target);
  const sp = spring({ frame: Math.max(0, frame - delay), fps, config: { damping: 16, stiffness: 95, mass: 1.0 } });
  const offsetEm = interpolate(sp, [0, 1], [-(d + 9) * 1.15, -d * 1.15]);
  const strip = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
  return (
    <span
      style={{
        display: "inline-block",
        height: "1.15em",
        overflow: "hidden",
        verticalAlign: "bottom",
        position: "relative",
      }}
    >
      <span style={{ display: "flex", flexDirection: "column", transform: `translateY(${offsetEm}em)` }}>
        {strip.map((n, idx) => (
          <span key={idx} style={{ height: "1.15em", lineHeight: "1.15em", textAlign: "center" }}>
            {n}
          </span>
        ))}
      </span>
    </span>
  );
};

export const DocumentaryBeat: React.FC<BeatProps> = ({
  kind = "news_highlight",
  source = "FACT REPORT",
  headline = "Verified Documentary Brief",
  highlight = "",
  value = "1979",
  label = "KEY DATA",
  sub = "",
  stamp = "",
  dateStr = "THE VIRAL GYAAN • DOCUMENTARY",
  imageUrl = "",
  placeFrom = "INDIA",
  placeTo = "TARGET",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isVertical = height > width;

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120, mass: 0.9 } });
  const drift = interpolate(frame, [0, durationInFrames], [1.0, 1.07]);
  const camRotY = interpolate(frame, [0, durationInFrames], [-3.2, 2.4]);
  const camRotZ = interpolate(frame, [0, durationInFrames], [-1.4, 1.4]);
  const hlSweep = spring({ frame: Math.max(0, frame - 14), fps, config: { damping: 18, stiffness: 90 } });
  const stampSpring = spring({ frame: Math.max(0, frame - 16), fps, config: { damping: 10, stiffness: 220 } });
  const drawPath = spring({ frame: Math.max(0, frame - 10), fps, config: { damping: 20, stiffness: 65 } });
  const wiggleX = Math.sin(frame * 0.14) * 3.5;
  const wiggleY = Math.cos(frame * 0.11) * 2.5;

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at 50% 42%, #1b2230 0%, #10141c 72%, #0a0c12 100%)",
        fontFamily: "'Noto Sans Devanagari', 'Poppins', 'Montserrat', sans-serif",
        justifyContent: "center",
        alignItems: "center",
        perspective: 1200,
        overflow: "hidden",
      }}
    >
      {/* Subtle Blueprint + Paper Grain Grid (No pure #000/#fff — Nitish/AEffecto documentary rule) */}
      <div
        style={{
          position: "absolute",
          inset: -40,
          backgroundImage:
            "linear-gradient(rgba(232,220,196,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(232,220,196,0.06) 1px, transparent 1px)",
          backgroundSize: "58px 58px",
          transform: `scale(${1 + (drift - 1) * 0.5}) translate(${wiggleX * 0.5}px, ${wiggleY * 0.5}px)`,
        }}
      />

      {/* 3D Camera Container */}
      <div
        style={{
          width: isVertical ? "88%" : "78%",
          transform: `scale(${(0.9 + 0.1 * enter) * drift}) rotateY(${camRotY}deg) translate(${wiggleX}px, ${(1 - enter) * 52 + wiggleY}px)`,
          transformStyle: "preserve-3d",
          opacity: Math.min(1, frame / 6),
        }}
      >
        {kind === "year_roll" ? (
          /* v6.35: AEffecto Rolling Odometer Year / Number Reveal */
          <div style={{ textAlign: "center", position: "relative" }}>
            <div
              style={{
                fontSize: isVertical ? 176 : 210,
                fontWeight: 900,
                background: "linear-gradient(180deg, #ffb300 0%, #ff6f00 68%, #2a1405 100%)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
                filter: "drop-shadow(0 0 38px rgba(255,150,0,0.45)) drop-shadow(0 16px 28px rgba(0,0,0,0.8))",
                letterSpacing: 6,
              }}
            >
              {String(value || "1979")
                .split("")
                .map((ch, idx) => (
                  <DigitColumn key={idx} target={ch} frame={frame} fps={fps} delay={idx * 4} />
                ))}
            </div>
            <div
              style={{
                display: "inline-block",
                marginTop: 26,
                padding: "12px 36px",
                borderRadius: 14,
                background: "rgba(242,238,228,0.09)",
                border: "2px solid rgba(255,180,0,0.5)",
                color: "#f2eee4",
                fontSize: isVertical ? 40 : 44,
                fontWeight: 800,
                letterSpacing: 2,
              }}
            >
              {label || headline}
            </div>
          </div>
        ) : kind === "shock_frame" ? (
          /* v6.35: Nitish Rajput Shock Montage — Big Red Textured Keyword Behind + Deep Glow + Z-Rotation */
          <div style={{ textAlign: "center", position: "relative", transform: `rotateZ(${camRotZ}deg)` }}>
            <div
              style={{
                fontSize: isVertical ? 148 : 185,
                fontWeight: 900,
                color: "#e51c23",
                textShadow: "0 0 48px rgba(229,28,35,0.65), 0 14px 32px rgba(0,0,0,0.85)",
                letterSpacing: 4,
                lineHeight: 1.05,
                transform: `scale(${0.92 + 0.14 * enter})`,
              }}
            >
              {highlight || headline}
            </div>
            {sub ? (
              <div
                style={{
                  marginTop: 28,
                  padding: "12px 30px",
                  display: "inline-block",
                  background: "rgba(18,18,22,0.82)",
                  borderLeft: "8px solid #e51c23",
                  color: "#f2eee4",
                  fontSize: isVertical ? 38 : 42,
                  fontWeight: 700,
                }}
              >
                {sub}
              </div>
            ) : null}
          </div>
        ) : kind === "map_netflix" ? (
          /* v6.35: AEffecto Netflix-Style Pure-SVG Map + Glowing Border Draw + Curved Red Route Arrow */
          <div
            style={{
              background: "linear-gradient(145deg, #1d2633 0%, #111722 100%)",
              borderRadius: 24,
              padding: 36,
              border: "2px solid rgba(242,238,228,0.14)",
              boxShadow: "0 36px 80px rgba(0,0,0,0.7)",
            }}
          >
            <div style={{ color: "#f2eee4", fontSize: 34, fontWeight: 900, letterSpacing: 2, marginBottom: 16 }}>
              {headline || `${placeFrom} → ${placeTo}`}
            </div>
            <svg viewBox="0 0 800 420" style={{ width: "100%", height: "auto", display: "block" }}>
              {/* Stylized Vector Region Border with Animated Glowing Stroke */}
              <path
                d="M110,270 L185,180 L285,150 L360,205 L330,300 L215,325 Z"
                fill="rgba(229,28,35,0.16)"
                stroke="#ff3b3b"
                strokeWidth="5"
                strokeDasharray="900"
                strokeDashoffset={Math.round(900 * (1 - drawPath))}
                style={{ filter: "drop-shadow(0 0 10px rgba(255,59,59,0.8))" }}
              />
              <path
                d="M480,145 L620,120 L700,210 L650,310 L515,285 Z"
                fill="rgba(255,193,7,0.14)"
                stroke="#ffc107"
                strokeWidth="5"
                strokeDasharray="900"
                strokeDashoffset={Math.round(900 * (1 - drawPath))}
                style={{ filter: "drop-shadow(0 0 10px rgba(255,193,7,0.75))" }}
              />
              {/* Curved Red Route / Attack Arrow */}
              <path
                d="M250,230 Q420,65 595,215"
                fill="none"
                stroke="#ff2a2a"
                strokeWidth="7"
                strokeLinecap="round"
                strokeDasharray="600"
                strokeDashoffset={Math.round(600 * (1 - hlSweep))}
                style={{ filter: "drop-shadow(0 0 12px rgba(255,42,42,0.85))" }}
              />
              <circle cx="250" cy="230" r="11" fill="#ff3b3b" />
              <circle cx="595" cy="215" r="11" fill="#ffc107" />
              <text x="200" y="365" fill="#f2eee4" fontSize="28" fontWeight="800">
                {placeFrom}
              </text>
              <text x="530" y="355" fill="#ffc107" fontSize="28" fontWeight="800">
                {placeTo}
              </text>
            </svg>
          </div>
        ) : kind === "photo_vintage" ? (
          /* v6.35: Vane Motion Old Photo Frame Zoom-Out + Vintage Sepia + Drop Shadow */
          <div style={{ textAlign: "center" }}>
            <div
              style={{
                display: "inline-block",
                background: "#f2eee4",
                padding: "22px 22px 64px",
                borderRadius: 8,
                boxShadow: "0 38px 85px rgba(0,0,0,0.78)",
                transform: `rotateZ(${camRotZ * 1.3}deg) scale(${1.08 - 0.08 * enter})`,
              }}
            >
              {imageUrl ? (
                <Img
                  src={imageUrl}
                  style={{
                    width: isVertical ? 720 : 820,
                    height: isVertical ? 540 : 460,
                    objectFit: "cover",
                    filter: "sepia(0.45) contrast(1.08)",
                    borderRadius: 4,
                  }}
                />
              ) : null}
              <div style={{ marginTop: 20, color: "#1c1a17", fontSize: 34, fontWeight: 800 }}>
                {headline} {dateStr ? `• ${dateStr}` : ""}
              </div>
            </div>
          </div>
        ) : kind === "stat_slam" ? (
          <div style={{ textAlign: "center", position: "relative" }}>
            {stamp ? (
              <div
                style={{
                  display: "inline-block",
                  marginBottom: 34,
                  padding: "10px 34px",
                  border: "8px solid #e62e2e",
                  borderRadius: 14,
                  color: "#ff3b3b",
                  background: "rgba(180,20,20,0.22)",
                  fontSize: 64,
                  fontWeight: 900,
                  letterSpacing: 4,
                  transform: `rotate(-10deg) scale(${1.7 - 0.7 * stampSpring})`,
                  opacity: frame >= 16 ? 1 : 0,
                  boxShadow: "0 18px 40px rgba(230,46,46,0.35)",
                }}
              >
                {stamp}
              </div>
            ) : null}
            <div
              style={{
                fontSize: 138,
                fontWeight: 900,
                color: "#ffd400",
                textShadow: "0 0 42px rgba(255,212,0,0.45), 0 12px 24px rgba(0,0,0,0.7)",
                lineHeight: 1.05,
              }}
            >
              {value}
            </div>
            <div
              style={{
                display: "inline-block",
                marginTop: 28,
                padding: "14px 36px",
                borderRadius: 16,
                background: "rgba(242,238,228,0.09)",
                border: "2px solid rgba(255,212,0,0.45)",
                color: "#f2eee4",
                fontSize: 44,
                fontWeight: 800,
                letterSpacing: 2,
              }}
            >
              {label}
            </div>
            {sub ? (
              <div style={{ marginTop: 26, color: "#cfd8e6", fontSize: 34, fontWeight: 500 }}>
                {sub}
              </div>
            ) : null}
          </div>
        ) : (
          /* News / Fact Highlighter Card with 3D Shadow, Warm Paper & Yellow Marker Sweep + Red Circle */
          <div
            style={{
              background: "#f2eee4",
              borderRadius: 24,
              padding: "46px 48px 54px",
              boxShadow: "0 36px 80px rgba(0,0,0,0.68)",
              borderTop: "14px solid #c62828",
              position: "relative",
            }}
          >
            <div style={{ color: "#b71c1c", fontSize: 36, fontWeight: 900, letterSpacing: 1.5 }}>
              {source}
            </div>
            <div style={{ color: "#5f636c", fontSize: 24, marginTop: 6, marginBottom: 24 }}>
              {dateStr}
            </div>
            <div style={{ height: 2, background: "#d4cec0", marginBottom: 30 }} />
            <div style={{ color: "#151820", fontSize: 48, fontWeight: 800, lineHeight: 1.38, position: "relative" }}>
              <span
                style={{
                  position: "relative",
                  display: "inline",
                  backgroundImage: "linear-gradient(90deg, #ffe036 0%, #ffe036 100%)",
                  backgroundRepeat: "no-repeat",
                  backgroundSize: `${Math.round(hlSweep * 100)}% 88%`,
                  backgroundPosition: "0 75%",
                  padding: "2px 8px",
                  borderRadius: 8,
                }}
              >
                {highlight || headline}
              </span>
              {highlight && headline !== highlight ? ` — ${headline}` : ""}
            </div>
          </div>
        )}
      </div>

      {/* Center-Focus Cinematic Vignette */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background: "radial-gradient(circle at 50% 50%, transparent 55%, rgba(0,0,0,0.68) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
