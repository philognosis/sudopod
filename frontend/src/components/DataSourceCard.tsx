"use client";

import { DataSource } from "@/types";
import { DatabaseIcon, CheckCircleIcon, ExclamationCircleIcon } from "./Icons";

interface DataSourceCardProps {
  source: DataSource;
  onSelect?: (source: DataSource) => void;
  isSelected?: boolean;
}

const typeIcons: Record<string, string> = {
  postgresql: "PG",
  mysql: "My",
  sqlite: "SQ",
  mssql: "MS",
  csv: "CSV",
  json: "JSON",
  parquet: "PAR",
  pdf: "PDF",
  docx: "DOC",
  audio: "AUD",
  video: "VID",
};

export default function DataSourceCard({
  source,
  onSelect,
  isSelected,
}: DataSourceCardProps) {
  const statusColor =
    source.status === "connected"
      ? "text-success-400"
      : source.status === "error"
      ? "text-error-400"
      : "text-dark-500";

  const statusIcon =
    source.status === "connected" ? (
      <CheckCircleIcon className="w-4 h-4 text-success-400" />
    ) : source.status === "error" ? (
      <ExclamationCircleIcon className="w-4 h-4 text-error-400" />
    ) : (
      <div className="w-4 h-4 rounded-full bg-dark-500" />
    );

  return (
    <div
      onClick={() => onSelect?.(source)}
      className={`glass-card p-4 cursor-pointer card-hover ${
        isSelected
          ? "ring-2 ring-primary-400 glow-primary"
          : "hover:border-primary-500/50"
      }`}
    >
      <div className="flex items-start gap-3">
        {/* Type badge */}
        <div className="flex-shrink-0 w-12 h-12 rounded-lg bg-dark-800 flex items-center justify-center">
          <span className="text-sm font-bold text-primary-400">
            {typeIcons[source.type] || <DatabaseIcon className="w-6 h-6" />}
          </span>
        </div>

        {/* Source info */}
        <div className="flex-grow min-w-0">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-dark-200 truncate">{source.name}</h4>
            {statusIcon}
          </div>

          <p className={`text-sm ${statusColor} capitalize`}>{source.status}</p>

          {source.tables && source.tables.length > 0 && (
            <p className="text-xs text-dark-500 mt-1">
              {source.tables.length} table{source.tables.length !== 1 ? "s" : ""}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
