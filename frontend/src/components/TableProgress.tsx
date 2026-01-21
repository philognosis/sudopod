"use client";

import { TableProgress as TableProgressType, StageStatus } from "@/types";
import { CheckCircleIcon, PlayCircleIcon, ClockIcon, TableCellsIcon } from "./Icons";

interface TableProgressProps {
  tables: TableProgressType[];
}

const statusConfig: Record<StageStatus, { icon: React.ReactNode; color: string }> = {
  completed: {
    icon: <CheckCircleIcon className="w-4 h-4" />,
    color: "text-success-400",
  },
  in_progress: {
    icon: <PlayCircleIcon className="w-4 h-4 animate-pulse" />,
    color: "text-primary-400",
  },
  pending: {
    icon: <ClockIcon className="w-4 h-4" />,
    color: "text-dark-500",
  },
  failed: {
    icon: <ClockIcon className="w-4 h-4" />,
    color: "text-error-400",
  },
};

export default function TableProgress({ tables }: TableProgressProps) {
  return (
    <div className="glass-card p-6">
      <h3 className="text-lg font-semibold text-dark-200 mb-4 flex items-center gap-2">
        <TableCellsIcon className="w-5 h-5 text-primary-400" />
        Table Progress
      </h3>

      <div className="space-y-3">
        {tables.map((table) => {
          const config = statusConfig[table.status];

          return (
            <div
              key={table.name}
              className={`p-3 rounded-lg border transition-all duration-300 ${
                table.status === "completed"
                  ? "border-success-500/30 bg-success-500/5"
                  : table.status === "in_progress"
                  ? "border-primary-500/30 bg-primary-500/5"
                  : "border-dark-700 bg-dark-800/50"
              }`}
            >
              {/* Table name and status */}
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className={config.color}>{config.icon}</span>
                  <span className="font-medium text-dark-200">{table.name}</span>
                </div>
                <span className={`text-sm font-mono ${config.color}`}>
                  {table.rowsGenerated.toLocaleString()} / {table.totalRows.toLocaleString()}
                </span>
              </div>

              {/* Progress bar */}
              <div className="h-2 bg-dark-800 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    table.status === "completed"
                      ? "bg-success-500"
                      : table.status === "in_progress"
                      ? "pipeline-progress-bar"
                      : "bg-dark-600"
                  }`}
                  style={{ width: `${table.progress}%` }}
                />
              </div>

              {/* Progress percentage */}
              <div className="mt-1 text-right">
                <span
                  className={`text-xs font-mono ${
                    table.status === "completed" ? "text-success-400" : "text-dark-400"
                  }`}
                >
                  {table.progress}%
                </span>
              </div>
            </div>
          );
        })}

        {tables.length === 0 && (
          <div className="text-center py-8 text-dark-500">
            No tables in progress
          </div>
        )}
      </div>
    </div>
  );
}
