"use client";

import { PipelineStage, StageStatus } from "@/types";
import {
  CheckCircleIcon,
  PlayCircleIcon,
  ClockIcon,
  ExclamationCircleIcon,
} from "./Icons";

interface PipelineProgressProps {
  stages: PipelineStage[];
  currentStage?: string;
  progress: number;
}

const statusIcons: Record<StageStatus, React.ReactNode> = {
  completed: <CheckCircleIcon className="w-5 h-5 text-success-400" />,
  in_progress: <PlayCircleIcon className="w-5 h-5 text-primary-400 animate-pulse" />,
  pending: <ClockIcon className="w-5 h-5 text-dark-500" />,
  failed: <ExclamationCircleIcon className="w-5 h-5 text-error-400" />,
};

const statusColors: Record<StageStatus, string> = {
  completed: "border-success-500 bg-success-500/10",
  in_progress: "border-primary-500 bg-primary-500/10 animate-pulse-glow",
  pending: "border-dark-600 bg-dark-800",
  failed: "border-error-500 bg-error-500/10",
};

export default function PipelineProgress({
  stages,
  currentStage,
  progress,
}: PipelineProgressProps) {
  return (
    <div className="glass-card p-6">
      {/* Overall progress */}
      <div className="mb-6">
        <div className="flex justify-between mb-2">
          <span className="text-sm font-medium text-dark-300">Overall Progress</span>
          <span className="text-sm font-bold text-primary-400">{progress}%</span>
        </div>
        <div className="h-3 bg-dark-800 rounded-full overflow-hidden">
          <div
            className="h-full pipeline-progress-bar rounded-full transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Stage list */}
      <div className="space-y-3">
        {stages.map((stage, index) => (
          <div
            key={stage.id}
            className={`flex items-center gap-4 p-3 rounded-lg border transition-all duration-300 ${
              statusColors[stage.status]
            } ${stage.id === currentStage ? "ring-2 ring-primary-400/50" : ""}`}
          >
            {/* Stage number */}
            <div
              className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${
                stage.status === "completed"
                  ? "bg-success-500 text-white"
                  : stage.status === "in_progress"
                  ? "bg-primary-500 text-white"
                  : "bg-dark-700 text-dark-400"
              }`}
            >
              {index + 1}
            </div>

            {/* Stage info */}
            <div className="flex-grow min-w-0">
              <div className="flex items-center gap-2">
                <span
                  className={`font-medium truncate ${
                    stage.status === "completed"
                      ? "text-success-400"
                      : stage.status === "in_progress"
                      ? "text-primary-400"
                      : "text-dark-400"
                  }`}
                >
                  {stage.name}
                </span>
                {statusIcons[stage.status]}
              </div>
              <p className="text-xs text-dark-500 truncate">{stage.description}</p>
            </div>

            {/* Stage progress (for in-progress stages) */}
            {stage.status === "in_progress" && stage.progress > 0 && (
              <div className="flex-shrink-0 w-16">
                <div className="text-xs text-right text-primary-400 font-mono">
                  {stage.progress}%
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
