"use client";

import { useEffect, useState, useCallback } from "react";

interface ConfettiPiece {
  id: number;
  x: number;
  delay: number;
  color: string;
}

interface VictoryOverlayProps {
  isVisible: boolean;
  onClose?: () => void;
  stats?: {
    tablesSeeded: number;
    totalRows: number;
    tablesSkipped: number;
  };
}

const CONFETTI_COLORS = [
  "#22c55e",
  "#4ade80",
  "#86efac",
  "#0ea5e9",
  "#38bdf8",
  "#d946ef",
  "#f0abfc",
  "#facc15",
];

export default function VictoryOverlay({ isVisible, onClose, stats }: VictoryOverlayProps) {
  const [confetti, setConfetti] = useState<ConfettiPiece[]>([]);
  const [showText, setShowText] = useState(false);

  const generateConfetti = useCallback(() => {
    const pieces: ConfettiPiece[] = [];
    for (let i = 0; i < 50; i++) {
      pieces.push({
        id: i,
        x: Math.random() * 100,
        delay: Math.random() * 2,
        color: CONFETTI_COLORS[Math.floor(Math.random() * CONFETTI_COLORS.length)],
      });
    }
    return pieces;
  }, []);

  useEffect(() => {
    if (isVisible) {
      setConfetti(generateConfetti());
      const timer = setTimeout(() => setShowText(true), 300);
      return () => clearTimeout(timer);
    } else {
      setShowText(false);
      setConfetti([]);
    }
  }, [isVisible, generateConfetti]);

  if (!isVisible) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-dark-950/90 backdrop-blur-sm"
      onClick={onClose}
    >
      {/* Confetti */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        {confetti.map((piece) => (
          <div
            key={piece.id}
            className="absolute w-3 h-3 animate-confetti"
            style={{
              left: `${piece.x}%`,
              top: "-20px",
              backgroundColor: piece.color,
              animationDelay: `${piece.delay}s`,
              transform: `rotate(${Math.random() * 360}deg)`,
            }}
          />
        ))}
      </div>

      {/* Victory message */}
      <div
        className={`text-center transition-all duration-700 transform ${
          showText ? "scale-100 opacity-100" : "scale-50 opacity-0"
        }`}
      >
        <div className="relative">
          {/* Glow effect */}
          <div className="absolute inset-0 blur-3xl bg-success-500/30 rounded-full" />

          {/* Main text */}
          <h1 className="relative text-7xl md:text-8xl font-black tracking-tight animate-victory-pulse">
            <span className="victory-text">SUDOS!</span>
          </h1>

          {/* Subtitle */}
          <p className="mt-6 text-2xl text-dark-300 animate-fade-in">
            Seeds packaged and ready for download
          </p>

          {/* Stats */}
          <div className="mt-8 flex justify-center gap-8 animate-slide-up">
            <div className="text-center">
              <div className="text-4xl font-bold text-success-400">{stats?.tablesSeeded ?? 0}</div>
              <div className="text-sm text-dark-400">Tables Seeded</div>
            </div>
            <div className="text-center">
              <div className="text-4xl font-bold text-primary-400">{stats?.totalRows?.toLocaleString() ?? 0}</div>
              <div className="text-sm text-dark-400">Rows Generated</div>
            </div>
            <div className="text-center">
              <div className="text-4xl font-bold text-warning-400">{stats?.tablesSkipped ?? 0}</div>
              <div className="text-sm text-dark-400">Skipped</div>
            </div>
          </div>

          {/* Close hint */}
          <p className="mt-12 text-dark-500 text-sm animate-pulse">
            Click anywhere to continue
          </p>
        </div>
      </div>
    </div>
  );
}
