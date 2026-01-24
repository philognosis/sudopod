"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { SourceResponse, JobHistoryItem } from "@/lib/api";

function formatDate(dateStr: string | null): string {
  if (!dateStr) return "-";
  const d = new Date(dateStr);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatDuration(start: string | null, end: string | null): string {
  if (!start || !end) return "-";
  const ms = new Date(end).getTime() - new Date(start).getTime();
  if (ms < 1000) return `${ms}ms`;
  const seconds = Math.round(ms / 1000);
  if (seconds < 60) return `${seconds}s`;
  return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    completed: "bg-success-500/20 text-success-400 border-success-500/30",
    running: "bg-primary-500/20 text-primary-400 border-primary-500/30",
    failed: "bg-error-500/20 text-error-400 border-error-500/30",
    queued: "bg-dark-700 text-dark-400 border-dark-600",
  };
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded-full border ${colors[status] || colors.queued}`}>
      {status}
    </span>
  );
}

function JobRow({ job }: { job: JobHistoryItem }) {
  const result = job.result;
  const outputFiles = result?.output_files || {};
  const tableStatuses = job.table_statuses || [];

  const statsText = result
    ? `${result.tables_completed ?? 0} tables, ${result.total_rows_generated?.toLocaleString() ?? 0} rows`
    : `${job.rows_generated?.toLocaleString() ?? 0} rows`;

  return (
    <div className="border border-dark-700 rounded-lg p-4 bg-dark-900/50">
      <div className="grid grid-cols-12 gap-4 items-center">
        {/* Run time */}
        <div className="col-span-3">
          <p className="text-sm text-dark-200">{formatDate(job.started_at || job.created_at)}</p>
          <p className="text-xs text-dark-500">Duration: {formatDuration(job.started_at, job.completed_at)}</p>
        </div>

        {/* Status */}
        <div className="col-span-2">
          <StatusBadge status={job.status} />
        </div>

        {/* Stats */}
        <div className="col-span-4">
          <p className="text-sm text-dark-300">{statsText}</p>
          {result?.tables_skipped ? (
            <p className="text-xs text-warning-400">{result.tables_skipped} skipped (empty)</p>
          ) : null}
        </div>

        {/* Download */}
        <div className="col-span-3 flex gap-2 justify-end">
          {job.status === "completed" && Object.keys(outputFiles).length > 0 && (
            <>
              <DownloadButton jobId={job.id} files={outputFiles} format="csv" />
              <DownloadButton jobId={job.id} files={outputFiles} format="json" />
            </>
          )}
        </div>
      </div>

      {/* Table breakdown */}
      {tableStatuses.length > 0 && (
        <div className="mt-3 pt-3 border-t border-dark-700">
          <div className="flex flex-wrap gap-2">
            {tableStatuses.map((t) => (
              <span key={t.table_name} className="text-xs px-2 py-1 rounded bg-dark-800 text-dark-300">
                {t.table_name}: {t.rows} rows
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function DownloadButton({
  jobId,
  files,
  format,
}: {
  jobId: string;
  files: Record<string, string[]>;
  format: "csv" | "json";
}) {
  const handleDownload = () => {
    // Download all files of this format
    const idx = format === "csv" ? 0 : 1;
    Object.values(files).forEach((filePair) => {
      if (filePair[idx]) {
        const url = api.getDownloadUrl(jobId, filePair[idx]);
        window.open(url, "_blank");
      }
    });
  };

  return (
    <button
      onClick={handleDownload}
      className="px-3 py-1.5 text-xs font-medium rounded border border-dark-600 hover:border-primary-500/50 text-dark-300 hover:text-primary-400 transition-colors"
    >
      {format.toUpperCase()}
    </button>
  );
}

function SourceAccordion({ source }: { source: SourceResponse }) {
  const [isOpen, setIsOpen] = useState(false);
  const [jobs, setJobs] = useState<JobHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);

  const handleToggle = async () => {
    setIsOpen(!isOpen);
    if (!isOpen && jobs.length === 0) {
      setLoading(true);
      try {
        const data = await api.getSourceJobs(source.id);
        setJobs(data);
      } catch (err) {
        console.error("Failed to load jobs:", err);
      } finally {
        setLoading(false);
      }
    }
  };

  const statusColor =
    source.status === "connected"
      ? "text-success-400"
      : source.status === "error"
      ? "text-error-400"
      : "text-dark-500";

  return (
    <div className="glass-card overflow-hidden">
      {/* Header */}
      <button
        onClick={handleToggle}
        className="w-full p-5 flex items-center justify-between hover:bg-dark-800/30 transition-colors"
      >
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-lg bg-dark-800 flex items-center justify-center">
            <span className="text-sm font-bold text-primary-400">
              {source.type === "postgresql" ? "PG" : source.type?.slice(0, 3).toUpperCase()}
            </span>
          </div>
          <div className="text-left">
            <h3 className="text-lg font-semibold text-dark-100">{source.name}</h3>
            <div className="flex items-center gap-3 mt-0.5">
              <span className={`text-sm capitalize ${statusColor}`}>{source.status}</span>
              {source.tables && source.tables.length > 0 && (
                <span className="text-xs text-dark-500">
                  {source.tables.length} table{source.tables.length !== 1 ? "s" : ""}
                </span>
              )}
            </div>
          </div>
        </div>

        <svg
          className={`w-5 h-5 text-dark-400 transition-transform ${isOpen ? "rotate-180" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* Accordion body */}
      {isOpen && (
        <div className="px-5 pb-5 border-t border-dark-700">
          {/* Column headers */}
          <div className="grid grid-cols-12 gap-4 py-3 text-xs font-medium text-dark-500 uppercase">
            <div className="col-span-3">Run Time</div>
            <div className="col-span-2">Status</div>
            <div className="col-span-4">Stats</div>
            <div className="col-span-3 text-right">Download</div>
          </div>

          {loading ? (
            <div className="py-8 text-center text-dark-500 text-sm">Loading job history...</div>
          ) : jobs.length === 0 ? (
            <div className="py-8 text-center text-dark-500 text-sm">
              No generation runs yet for this source.
            </div>
          ) : (
            <div className="space-y-2">
              {jobs.map((job) => (
                <JobRow key={job.id} job={job} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function SourcesPage() {
  const [sources, setSources] = useState<SourceResponse[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadSources() {
      try {
        const data = await api.listSources();
        setSources(data);
      } catch (err) {
        console.error("Failed to load sources:", err);
      } finally {
        setLoading(false);
      }
    }
    loadSources();
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gradient">Data Sources</h1>
          <p className="text-dark-400 mt-2">
            View connected sources and their generation history
          </p>
        </div>
        <a
          href="/"
          className="px-4 py-2 text-sm font-medium rounded-lg border border-dark-600 text-dark-300 hover:text-primary-400 hover:border-primary-500/50 transition-colors"
        >
          Back to Dashboard
        </a>
      </div>

      {/* Source list */}
      {loading ? (
        <div className="text-center py-16 text-dark-500">Loading sources...</div>
      ) : sources.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-dark-400 text-lg">No data sources configured.</p>
          <p className="text-dark-500 mt-2">
            Go to the <a href="/" className="text-primary-400 hover:underline">Dashboard</a> to add a data source.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {sources.map((source) => (
            <SourceAccordion key={source.id} source={source} />
          ))}
        </div>
      )}
    </div>
  );
}
