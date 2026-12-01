import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export interface SceneItem {
  label?: string;
  value?: string | number;
  sub?: string;
  image?: string;
  highlight?: boolean;
  color?: string;
  x?: number;
  y?: number;
}

export interface CustomSvgEl {
  type?: "rect" | "circle" | "line" | "arrow" | "text" | "pill";
  x?: number;
  y?: number;
  x2?: number;
  y2?: number;
  w?: number;
  h?: number;
  r?: number;
  text?: string;
  color?: string;
  bg?: string;
  delay?: number;
}

export interface DynamicSceneProps {
  mode?: "evidence_board" | "map_tactical" | "flowchart_3d" | "data_visual" | "cutout_story" | "custom_diagram";
  stage?: "dark_cinema" | "cutting_mat" | "wood_desk" | "blueprint" | "vintage_paper";
  layout?: "bars" | "table" | "gauge" | "timeline_compare" | "split" | "route" | "zones";
  title?: string;
  headline?: string;
  body?: string;
  highlight?: string;
  circleWord?: string;
  source?: string;
  sub?: string;
  stamp?: string;
  timelineDate?: string;
  bgImage?: string;
  subjectImage?: string;
  items?: SceneItem[];
  svgElements?: CustomSvgEl[];
  cameraMove?: "push" | "pan_right" | "pan_left" | "tilt_3d" | "zoom_out";
  accentColor?: string;
  durationInFrames?: number;
  width?: number;
  height?: number;
  fps?: number;
}

const STAGE_BG: Record<string, string> = {
  dark_cinema: "radial-gradient(circle at 50% 38%, #1c2638 0%, #0b0f18 70%, #05070c 100%)",
  cutting_mat: "radial-gradient(circle at 50% 45%, #0e5a44 0%, #07392b 72%, #042219 100%)",
  wood_desk: "radial-gradient(circle at 50% 40%, #4d301d 0%, #2a180d 72%, #140b06 100%)",
  blueprint: "radial-gradient(circle at 50% 40%, #14365c 0%, #0b203a 72%, #061224 100%)",
  vintage_paper: "radial-gradient(circle at 50% 40%, #3a3126 0%, #1e1913 72%, #0e0b08 100%)",
};

const renderHighlightedText = (
  text: string,
  highlight: string,
  circleWord: string,
  hlProgress: number
) => {
  if (!text) return null;
  const target = (highlight || "").trim();
  const circle = (circleWord || "").trim();
  if (!target && !circle) return <span>{text}</span>;

  const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const parts: string[] = [];
  if (target) parts.push(esc(target));
  if (circle && circle.toLowerCase() !== target.toLowerCase()) parts.push(esc(circle));
  const rx = new RegExp(`(${parts.join("|")})`, "gi");
  const chunks = text.split(rx);

  return (
    <>
      {chunks.map((ch, idx) => {
        const low = ch.toLowerCase();
        const isHl = target && low === target.toLowerCase();
        const isCir = circle && low === circle.toLowerCase();
        if (isHl) {
          return (
            <span
              key={idx}
              style={{
                position: "relative",
                display: "inline",
                padding: "2px 6px",
                color: "#0b0f17",
                fontWeight: 800,
                backgroundImage: "linear-gradient(90deg, #facc15 0%, #fde047 100%)",
                backgroundRepeat: "no-repeat",
                backgroundSize: `${Math.round(Math.min(1, Math.max(0, hlProgress)) * 100)}% 100%`,
                borderRadius: 4,
              }}
            >
              {ch}
            </span>
          );
        }
        if (isCir) {
          return (
            <span
              key={idx}
              style={{
                position: "relative",
                display: "inline-block",
                padding: "0 8px",
                fontWeight: 900,
                border: `4px solid rgba(239, 68, 68, ${Math.min(1, hlProgress * 1.3)})`,
                borderRadius: "50%",
              }}
            >
              {ch}
            </span>
          );
        }
        return <span key={idx}>{ch}</span>;
      })}
    </>
  );
};

export const DynamicScene: React.FC<DynamicSceneProps> = (props) => {
  const {
    mode = "evidence_board",
    stage = "dark_cinema",
    layout = "bars",
    title = "",
    headline = "",
    body = "",
    highlight = "",
    circleWord = "",
    source = "FACT FILE",
    sub = "",
    stamp = "",
    timelineDate = "",
    bgImage = "",
    subjectImage = "",
    items = [],
    svgElements = [],
    cameraMove = "tilt_3d",
    accentColor = "#ef4444",
  } = props;

  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isVertical = height > width;

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 115, mass: 0.9 } });
  const hlSweep = spring({ frame: Math.max(0, frame - 12), fps, config: { damping: 18, stiffness: 85 } });
  const stampIn = spring({ frame: Math.max(0, frame - 18), fps, config: { damping: 9, stiffness: 230 } });

  const prog = interpolate(frame, [0, Math.max(1, durationInFrames)], [0, 1], { extrapolateRight: "clamp" });
  const camScale =
    cameraMove === "zoom_out"
      ? interpolate(prog, [0, 1], [1.1, 1.0])
      : interpolate(prog, [0, 1], [1.0, 1.07]);
  const camTx =
    cameraMove === "pan_right"
      ? interpolate(prog, [0, 1], [-24, 24])
      : cameraMove === "pan_left"
      ? interpolate(prog, [0, 1], [24, -24])
      : 0;
  const camRotY =
    cameraMove === "tilt_3d" ? interpolate(prog, [0, 1], [-3.5, 3.0]) : interpolate(prog, [0, 1], [-1.5, 1.5]);
  const shakeX = stamp && frame >= 18 && frame <= 24 ? Math.sin(frame * 14) * 7 : 0;

  // Keep bottom 24% safe for subtitles on 9:16 vertical Shorts
  const padBottom = isVertical ? Math.round(height * 0.23) : Math.round(height * 0.1);
  const padTop = isVertical ? Math.round(height * 0.08) : Math.round(height * 0.07);
  const safeH = height - padTop - padBottom;
  const safeW = Math.round(width * (isVertical ? 0.9 : 0.86));

  const gridColor =
    stage === "cutting_mat"
      ? "rgba(255,255,255,0.13)"
      : stage === "blueprint"
      ? "rgba(147,197,253,0.14)"
      : "rgba(255,255,255,0.06)";

  return (
    <AbsoluteFill
      style={{
        background: STAGE_BG[stage] || STAGE_BG.dark_cinema,
        fontFamily: "'Noto Sans Devanagari', 'Poppins', 'Montserrat', sans-serif",
        overflow: "hidden",
        perspective: 1200,
      }}
    >
      {/* Optional Real Topic Photo Backdrop with Documentary Grade */}
      {bgImage ? (
        <img
          src={bgImage}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: mode === "map_tactical" ? 0.34 : 0.28,
            filter: "contrast(1.12) saturate(0.75) brightness(0.65) blur(3px)",
            transform: `scale(${1.05 + prog * 0.08})`,
          }}
        />
      ) : null}

      {/* Tactile Grid / Mat Overlay */}
      <div
        style={{
          position: "absolute",
          inset: -40,
          backgroundImage: `linear-gradient(${gridColor} 1px, transparent 1px), linear-gradient(90deg, ${gridColor} 1px, transparent 1px)`,
          backgroundSize: stage === "cutting_mat" ? "48px 48px" : "68px 68px",
          transform: `scale(${1 + prog * 0.05}) translateX(${camTx * 0.4}px)`,
        }}
      />

      {/* Cinematic Vignette */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: "radial-gradient(circle at 50% 45%, rgba(0,0,0,0) 42%, rgba(0,0,0,0.68) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* 3D Camera Stage */}
      <div
        style={{
          position: "absolute",
          top: padTop,
          left: (width - safeW) / 2,
          width: safeW,
          height: safeH,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          transform: `translateX(${camTx + shakeX}px) scale(${(0.9 + 0.1 * enter) * camScale}) rotateY(${camRotY}deg)`,
          transformStyle: "preserve-3d",
          opacity: Math.min(1, frame / 5),
        }}
      >
        {/* Top Context Kicker / Title */}
        {title ? (
          <div
            style={{
              marginBottom: isVertical ? 22 : 16,
              padding: "8px 22px",
              borderRadius: 8,
              background: "rgba(9,13,22,0.82)",
              borderLeft: `6px solid ${accentColor}`,
              color: "#f8fafc",
              fontSize: isVertical ? 32 : 30,
              fontWeight: 900,
              letterSpacing: 1.5,
              textTransform: "uppercase",
              boxShadow: "0 12px 32px rgba(0,0,0,0.45)",
              textAlign: "center",
              maxWidth: "94%",
            }}
          >
            {title}
          </div>
        ) : null}

        {/* MODE 1: EVIDENCE BOARD (Nitish / Dhruv / Indira Newspaper + Highlighter) */}
        {mode === "evidence_board" ? (
          <div
            style={{
              width: "100%",
              display: "flex",
              flexDirection: isVertical ? "column" : "row",
              gap: 24,
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            {subjectImage ? (
              <div
                style={{
                  width: isVertical ? 300 : 340,
                  height: isVertical ? 300 : 380,
                  borderRadius: 16,
                  overflow: "hidden",
                  border: "5px solid #f5efe0",
                  boxShadow: "0 24px 55px rgba(0,0,0,0.65)",
                  transform: `rotate(${isVertical ? -2.5 : -3}deg)`,
                  flexShrink: 0,
                  background: "#111827",
                }}
              >
                <img src={subjectImage} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
            ) : null}
            <div
              style={{
                flex: 1,
                background: "linear-gradient(180deg, #faf6ea 0%, #ede3cc 100%)",
                color: "#111827",
                padding: isVertical ? "32px 30px" : "36px 40px",
                borderRadius: 8,
                borderTop: `10px solid ${accentColor}`,
                boxShadow: "0 28px 65px rgba(0,0,0,0.7)",
                transform: `rotate(${isVertical ? 1.0 : 1.5}deg)`,
                width: "100%",
              }}
            >
              <div
                style={{
                  fontSize: isVertical ? 22 : 20,
                  fontWeight: 900,
                  letterSpacing: 2.5,
                  color: "#b91c1c",
                  textTransform: "uppercase",
                  borderBottom: "2px solid rgba(17,24,39,0.22)",
                  paddingBottom: 10,
                  marginBottom: 16,
                }}
              >
                {source || "DOCUMENTARY RECORD"}
              </div>
              <div
                style={{
                  fontSize: isVertical ? 40 : 42,
                  fontWeight: 900,
                  lineHeight: 1.24,
                  marginBottom: body ? 16 : 0,
                }}
              >
                {renderHighlightedText(headline || title, highlight, circleWord, hlSweep)}
              </div>
              {body ? (
                <div style={{ fontSize: isVertical ? 26 : 25, lineHeight: 1.45, color: "#1f2937", fontWeight: 600 }}>
                  {renderHighlightedText(body, highlight, circleWord, hlSweep)}
                </div>
              ) : null}
            </div>
          </div>
        ) : null}

        {/* MODE 2: MAP TACTICAL (Rice vs Roti / Indira / Nitish Tactical Maps) */}
        {mode === "map_tactical" ? (
          <div
            style={{
              position: "relative",
              width: "100%",
              height: isVertical ? safeH * 0.78 : safeH * 0.82,
              borderRadius: 18,
              border: "2px solid rgba(255,255,255,0.16)",
              background: "radial-gradient(circle at 50% 50%, #16302b 0%, #0a1419 72%, #05090d 100%)",
              boxShadow: "0 26px 70px rgba(0,0,0,0.72)",
              overflow: "hidden",
            }}
          >
            {subjectImage ? (
              <img
                src={subjectImage}
                style={{
                  position: "absolute",
                  inset: 0,
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                  opacity: 0.62,
                  filter: "contrast(1.15) saturate(1.05)",
                }}
              />
            ) : null}
            {/* SVG Tactical Overlay: Red Dividing Line / Animated Route / Radar Pulses */}
            <svg viewBox="0 0 1000 1000" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
              {layout === "split" ? (
                <line
                  x1="140"
                  y1="820"
                  x2={140 + 720 * Math.min(1, enter)}
                  y2={820 - 640 * Math.min(1, enter)}
                  stroke="#ef4444"
                  strokeWidth="18"
                  strokeLinecap="round"
                  style={{ filter: "drop-shadow(0 0 14px rgba(239,68,68,0.85))" }}
                />
              ) : (
                <path
                  d="M 180 760 Q 440 480 800 240"
                  fill="none"
                  stroke="#ef4444"
                  strokeWidth="12"
                  strokeDasharray="24 16"
                  strokeDashoffset={Math.round((1 - prog) * 320)}
                  style={{ filter: "drop-shadow(0 0 10px rgba(239,68,68,0.8))" }}
                />
              )}
              {/* Radar Pulse Circles */}
              {[0, 1].map((k) => {
                const px = k === 0 ? 250 : 750;
                const py = k === 0 ? 340 : 660;
                const pulse = ((frame * 2 + k * 25) % 60) / 60;
                return (
                  <g key={k}>
                    <circle
                      cx={px}
                      cy={py}
                      r={22 + pulse * 70}
                      fill="none"
                      stroke="#ef4444"
                      strokeWidth="5"
                      opacity={1 - pulse}
                    />
                    <circle cx={px} cy={py} r="14" fill="#facc15" stroke="#ef4444" strokeWidth="5" />
                  </g>
                );
              })}
            </svg>
            {/* Floating Tactical Cards / Cutouts */}
            {(items || []).slice(0, 4).map((it, idx) => {
              const s = spring({ frame: Math.max(0, frame - 6 - idx * 8), fps, config: { damping: 12, stiffness: 140 } });
              const topPct = idx === 0 ? "16%" : idx === 1 ? "56%" : idx === 2 ? "16%" : "56%";
              const leftPct = idx % 2 === 0 ? "8%" : "52%";
              return (
                <div
                  key={idx}
                  style={{
                    position: "absolute",
                    top: topPct,
                    left: leftPct,
                    width: "40%",
                    background: "rgba(9,13,22,0.88)",
                    border: `3px solid ${it.highlight ? "#facc15" : accentColor}`,
                    borderRadius: 14,
                    padding: "14px 16px",
                    transform: `scale(${0.6 + 0.4 * s})`,
                    opacity: s,
                    boxShadow: "0 14px 35px rgba(0,0,0,0.65)",
                  }}
                >
                  {it.image ? (
                    <img
                      src={it.image}
                      style={{
                        width: "100%",
                        height: isVertical ? 110 : 95,
                        objectFit: "cover",
                        borderRadius: 8,
                        marginBottom: 8,
                      }}
                    />
                  ) : null}
                  <div style={{ color: "#facc15", fontSize: isVertical ? 28 : 26, fontWeight: 900, lineHeight: 1.15 }}>
                    {it.label || ""}
                  </div>
                  {it.value !== undefined && it.value !== "" ? (
                    <div style={{ color: "#ffffff", fontSize: isVertical ? 24 : 22, fontWeight: 800, marginTop: 4 }}>
                      {String(it.value)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        ) : null}

        {/* MODE 3: FLOWCHART 3D (Nitish Option 1/2/3 + Branching Arrows) */}
        {mode === "flowchart_3d" ? (
          <div style={{ width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
            <div
              style={{
                background: "rgba(15,23,42,0.92)",
                border: `4px solid ${accentColor}`,
                borderRadius: 14,
                padding: "18px 34px",
                color: "#ffffff",
                fontSize: isVertical ? 36 : 38,
                fontWeight: 900,
                textAlign: "center",
                boxShadow: "0 18px 45px rgba(0,0,0,0.6)",
                maxWidth: "92%",
              }}
            >
              {headline || title}
            </div>
            {/* Animated Yellow Dotted Branching Arrows */}
            <svg viewBox="0 0 900 110" style={{ width: "86%", height: isVertical ? 76 : 86 }}>
              <path
                d="M 450 5 C 450 55, 160 35, 160 100"
                fill="none"
                stroke="#facc15"
                strokeWidth="7"
                strokeDasharray="16 12"
                strokeDashoffset={Math.round((1 - hlSweep) * 200)}
              />
              <path
                d="M 450 5 L 450 100"
                fill="none"
                stroke="#facc15"
                strokeWidth="7"
                strokeDasharray="16 12"
                strokeDashoffset={Math.round((1 - hlSweep) * 200)}
              />
              <path
                d="M 450 5 C 450 55, 740 35, 740 100"
                fill="none"
                stroke="#facc15"
                strokeWidth="7"
                strokeDasharray="16 12"
                strokeDashoffset={Math.round((1 - hlSweep) * 200)}
              />
            </svg>
            <div
              style={{
                width: "100%",
                display: "flex",
                flexDirection: isVertical && (items || []).length > 2 ? "column" : "row",
                gap: 18,
                justifyContent: "center",
              }}
            >
              {(items || []).slice(0, 3).map((it, idx) => {
                const s = spring({ frame: Math.max(0, frame - 10 - idx * 8), fps, config: { damping: 13, stiffness: 130 } });
                return (
                  <div
                    key={idx}
                    style={{
                      flex: 1,
                      background: it.highlight ? "rgba(250,204,21,0.16)" : "rgba(15,23,42,0.88)",
                      border: `3px solid ${it.highlight ? "#facc15" : "rgba(255,255,255,0.22)"}`,
                      borderRadius: 14,
                      padding: "18px 20px",
                      transform: `translateY(${(1 - s) * 34}px) scale(${0.92 + 0.08 * s})`,
                      opacity: s,
                      boxShadow: "0 16px 38px rgba(0,0,0,0.55)",
                    }}
                  >
                    <div style={{ color: "#facc15", fontSize: 20, fontWeight: 900, letterSpacing: 1.5, marginBottom: 6 }}>
                      {`OPTION ${idx + 1}`}
                    </div>
                    {it.image ? (
                      <img
                        src={it.image}
                        style={{ width: "100%", height: 110, objectFit: "cover", borderRadius: 8, marginBottom: 10 }}
                      />
                    ) : null}
                    <div style={{ color: "#ffffff", fontSize: isVertical ? 28 : 26, fontWeight: 900, lineHeight: 1.2 }}>
                      {it.label || ""}
                    </div>
                    {it.sub ? (
                      <div style={{ color: "#cbd5e1", fontSize: isVertical ? 22 : 20, marginTop: 6, fontWeight: 600 }}>
                        {it.sub}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          </div>
        ) : null}

        {/* MODE 4: DATA VISUAL (Dhruv Tables / Live Bars / Nitish 3-Column Compare) */}
        {mode === "data_visual" ? (
          <div
            style={{
              width: "100%",
              background: "rgba(9,13,22,0.88)",
              border: "2px solid rgba(255,255,255,0.16)",
              borderRadius: 18,
              padding: isVertical ? "28px 24px" : "30px 36px",
              boxShadow: "0 26px 70px rgba(0,0,0,0.7)",
            }}
          >
            {headline ? (
              <div
                style={{
                  color: "#ffffff",
                  fontSize: isVertical ? 36 : 38,
                  fontWeight: 900,
                  marginBottom: 22,
                  textAlign: "center",
                }}
              >
                {headline}
              </div>
            ) : null}
            {layout === "table" ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                {(items || []).slice(0, 6).map((it, idx) => {
                  const s = spring({ frame: Math.max(0, frame - 6 - idx * 5), fps, config: { damping: 16, stiffness: 140 } });
                  const active = Boolean(it.highlight);
                  return (
                    <div
                      key={idx}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        padding: "16px 22px",
                        borderRadius: 10,
                        background: active ? "linear-gradient(90deg, #facc15 0%, #eab308 100%)" : "rgba(255,255,255,0.06)",
                        color: active ? "#090d16" : "#f8fafc",
                        fontWeight: 800,
                        fontSize: isVertical ? 28 : 28,
                        transform: `translateX(${(1 - s) * -30}px)`,
                        opacity: s,
                      }}
                    >
                      <span>{it.label || ""}</span>
                      <span style={{ fontWeight: 900 }}>{String(it.value ?? "")}</span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
                {(items || []).slice(0, 5).map((it, idx) => {
                  const numVal = Number(String(it.value ?? "0").replace(/[^0-9.]/g, "")) || 50;
                  const maxVal = Math.max(
                    1,
                    ...(items || []).map((x) => Number(String(x.value ?? "0").replace(/[^0-9.]/g, "")) || 1)
                  );
                  const pct = Math.min(100, Math.max(12, (numVal / maxVal) * 100));
                  const barS = spring({ frame: Math.max(0, frame - 8 - idx * 6), fps, config: { damping: 15, stiffness: 110 } });
                  return (
                    <div key={idx}>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          color: "#f8fafc",
                          fontSize: isVertical ? 26 : 25,
                          fontWeight: 800,
                          marginBottom: 8,
                        }}
                      >
                        <span>{it.label || ""}</span>
                        <span style={{ color: it.highlight ? "#facc15" : "#38bdf8", fontWeight: 900 }}>
                          {String(it.value ?? "")}
                        </span>
                      </div>
                      <div
                        style={{
                          width: "100%",
                          height: isVertical ? 30 : 28,
                          borderRadius: 999,
                          background: "rgba(255,255,255,0.12)",
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            width: `${pct * barS}%`,
                            height: "100%",
                            borderRadius: 999,
                            background: it.highlight
                              ? "linear-gradient(90deg, #facc15 0%, #f97316 100%)"
                              : `linear-gradient(90deg, ${it.color || "#38bdf8"} 0%, #2563eb 100%)`,
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ) : null}

        {/* MODE 5: CUTOUT STORY (PM Languages / Raghav Chadha / APJ Kalam) */}
        {mode === "cutout_story" ? (
          <div style={{ width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 22 }}>
            {subjectImage ? (
              <div
                style={{
                  position: "relative",
                  width: isVertical ? 420 : 400,
                  height: isVertical ? 460 : 380,
                  borderRadius: 16,
                  border: "8px solid #faf6ea",
                  boxShadow: "0 28px 65px rgba(0,0,0,0.7)",
                  overflow: "hidden",
                  transform: `rotate(${interpolate(prog, [0, 1], [-2, 1.5])}deg)`,
                  background: "#0f172a",
                }}
              >
                <img src={subjectImage} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
            ) : null}
            {/* Torn Paper Label Strips */}
            <div style={{ display: "flex", flexWrap: "wrap", gap: 14, justifyContent: "center", maxWidth: "96%" }}>
              {(items || []).slice(0, 6).map((it, idx) => {
                const s = spring({ frame: Math.max(0, frame - 8 - idx * 6), fps, config: { damping: 12, stiffness: 150 } });
                return (
                  <div
                    key={idx}
                    style={{
                      background: it.highlight ? "#facc15" : "#faf6ea",
                      color: it.highlight ? "#090d16" : "#1d4ed8",
                      padding: "12px 24px",
                      borderRadius: 6,
                      fontSize: isVertical ? 30 : 28,
                      fontWeight: 900,
                      boxShadow: "0 12px 28px rgba(0,0,0,0.5)",
                      transform: `scale(${0.6 + 0.4 * s}) rotate(${idx % 2 === 0 ? -1.8 : 1.8}deg)`,
                      opacity: s,
                    }}
                  >
                    {it.label || String(it.value || "")}
                  </div>
                );
              })}
            </div>
            {headline ? (
              <div
                style={{
                  color: "#ffffff",
                  fontSize: isVertical ? 34 : 36,
                  fontWeight: 900,
                  textAlign: "center",
                  textShadow: "0 6px 22px rgba(0,0,0,0.8)",
                }}
              >
                {headline}
              </div>
            ) : null}
          </div>
        ) : null}

        {/* MODE 6: CUSTOM DIAGRAM (Zero-Template AI-Authored Animated Vector Scene) */}
        {mode === "custom_diagram" ? (
          <div
            style={{
              width: "100%",
              height: isVertical ? safeH * 0.8 : safeH * 0.82,
              background: "rgba(9,13,22,0.86)",
              border: "2px solid rgba(255,255,255,0.16)",
              borderRadius: 18,
              padding: 18,
              boxShadow: "0 26px 70px rgba(0,0,0,0.7)",
              position: "relative",
            }}
          >
            <svg viewBox="0 0 1000 1000" style={{ width: "100%", height: "100%" }}>
              {(svgElements || []).slice(0, 18).map((el, idx) => {
                const d = Number(el.delay || idx * 4);
                const s = spring({ frame: Math.max(0, frame - d), fps, config: { damping: 14, stiffness: 130 } });
                const x = Number(el.x ?? 500);
                const y = Number(el.y ?? 500);
                const col = el.color || "#facc15";
                if (el.type === "circle") {
                  return (
                    <circle
                      key={idx}
                      cx={x}
                      cy={y}
                      r={Number(el.r || 60) * s}
                      fill={el.bg || "rgba(250,204,21,0.18)"}
                      stroke={col}
                      strokeWidth="6"
                      opacity={s}
                    />
                  );
                }
                if (el.type === "rect" || el.type === "pill") {
                  const w = Number(el.w || 260);
                  const h = Number(el.h || 90);
                  return (
                    <g key={idx} opacity={s}>
                      <rect
                        x={x - w / 2}
                        y={y - h / 2}
                        width={w}
                        height={h}
                        rx={el.type === "pill" ? h / 2 : 16}
                        fill={el.bg || "rgba(30,41,59,0.92)"}
                        stroke={col}
                        strokeWidth="5"
                      />
                      {el.text ? (
                        <text
                          x={x}
                          y={y + 10}
                          textAnchor="middle"
                          fill="#ffffff"
                          fontSize="30"
                          fontWeight="800"
                        >
                          {el.text}
                        </text>
                      ) : null}
                    </g>
                  );
                }
                if (el.type === "line" || el.type === "arrow") {
                  const x2 = Number(el.x2 ?? x + 150);
                  const y2 = Number(el.y2 ?? y);
                  return (
                    <line
                      key={idx}
                      x1={x}
                      y1={y}
                      x2={x + (x2 - x) * s}
                      y2={y + (y2 - y) * s}
                      stroke={col}
                      strokeWidth="8"
                      strokeDasharray={el.type === "arrow" ? "16 10" : undefined}
                      strokeLinecap="round"
                    />
                  );
                }
                return (
                  <text
                    key={idx}
                    x={x}
                    y={y}
                    textAnchor="middle"
                    fill={col}
                    fontSize={Number(el.r || 38)}
                    fontWeight="900"
                    opacity={s}
                  >
                    {el.text || ""}
                  </text>
                );
              })}
            </svg>
          </div>
        ) : null}

        {/* Optional Red Rubber Stamp Slam (INVALID / SCAM / LEAKED / RESIGNED) */}
        {stamp ? (
          <div
            style={{
              position: "absolute",
              top: isVertical ? "6%" : "8%",
              right: "4%",
              padding: "10px 30px",
              border: "7px solid #ef4444",
              borderRadius: 12,
              color: "#ff3b3b",
              background: "rgba(127,29,29,0.28)",
              fontSize: isVertical ? 54 : 58,
              fontWeight: 900,
              letterSpacing: 4,
              textTransform: "uppercase",
              transform: `rotate(-12deg) scale(${1.8 - 0.8 * stampIn})`,
              opacity: frame >= 18 ? 1 : 0,
              boxShadow: "0 16px 40px rgba(239,68,68,0.4)",
            }}
          >
            {stamp}
          </div>
        ) : null}

        {/* Optional Sub Caption */}
        {sub ? (
          <div
            style={{
              marginTop: 18,
              color: "#e2e8f0",
              fontSize: isVertical ? 26 : 24,
              fontWeight: 700,
              textAlign: "center",
              maxWidth: "90%",
              textShadow: "0 4px 16px rgba(0,0,0,0.8)",
            }}
          >
            {sub}
          </div>
        ) : null}
      </div>

      {/* Optional Nitish-Style Bottom Date Timeline Bar */}
      {timelineDate ? (
        <div
          style={{
            position: "absolute",
            bottom: isVertical ? Math.round(height * 0.19) : 34,
            left: "8%",
            width: "84%",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <div
            style={{
              background: "#ef4444",
              color: "#ffffff",
              padding: "6px 20px",
              borderRadius: 8,
              fontSize: isVertical ? 24 : 22,
              fontWeight: 900,
              letterSpacing: 1.5,
              marginBottom: 8,
              boxShadow: "0 8px 22px rgba(239,68,68,0.5)",
            }}
          >
            {timelineDate}
          </div>
          <div style={{ width: "100%", height: 4, background: "rgba(255,255,255,0.35)", borderRadius: 4, position: "relative" }}>
            <div
              style={{
                position: "absolute",
                top: -6,
                left: `${Math.round(35 + prog * 30)}%`,
                width: 16,
                height: 16,
                borderRadius: "50%",
                background: "#ffffff",
                boxShadow: "0 0 14px #facc15",
              }}
            />
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
