"use client";

import { useState, useCallback, useEffect } from "react";
import PipelineProgress from "@/components/PipelineProgress";
import TableProgress from "@/components/TableProgress";
import VictoryOverlay from "@/components/VictoryOverlay";
import DataSourceCard from "@/components/DataSourceCard";
import AddSourceModal from "@/components/AddSourceModal";
import Button from "@/components/Button";
import {
  DatabaseIcon,
  ShieldCheckIcon,
  ChartBarIcon,
  PlayIcon,
  PlusIcon,
} from "@/components/Icons";
import { api } from "@/lib/api";
import type { PipelineStatusResponse } from "@/lib/api";
import type {
  PipelineStage,
  TableProgress as TableProgressType,
  DataSource,
} from "@/types";

// Check if we're in demo mode (env var or fallback to true if backend unavailable)
const ENV_DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

// Demo data for initial state
const DEMO_STAGES: PipelineStage[] = [
  { id: "connect", name: "Connecting", description: "Establishing database connection", status: "completed", progress: 100 },
  { id: "schema", name: "Analyzing Schema", description: "Discovering tables and columns", status: "completed", progress: 100 },
  { id: "pii", name: "Detecting PII", description: "Identifying sensitive data patterns", status: "completed", progress: 100 },
  { id: "patterns", name: "Learning Patterns", description: "Analyzing data distributions", status: "in_progress", progress: 65 },
  { id: "relations", name: "Discovering Relations", description: "Mapping foreign key relationships", status: "pending", progress: 0 },
  { id: "train", name: "Training Models", description: "Building generative models", status: "pending", progress: 0 },
  { id: "plan", name: "Planning Generation", description: "Creating execution plan", status: "pending", progress: 0 },
  { id: "generate", name: "Generating Data", description: "Producing synthetic records", status: "pending", progress: 0 },
  { id: "validate", name: "Validating Output", description: "Ensuring quality and privacy", status: "pending", progress: 0 },
];

const DEMO_TABLES: TableProgressType[] = [
  { name: "employees", status: "completed", rowsGenerated: 1000, totalRows: 1000, progress: 100 },
  { name: "departments", status: "completed", rowsGenerated: 10, totalRows: 10, progress: 100 },
  { name: "salaries", status: "in_progress", rowsGenerated: 450, totalRows: 1000, progress: 45 },
  { name: "performance_reviews", status: "pending", rowsGenerated: 0, totalRows: 500, progress: 0 },
  { name: "org_hierarchy", status: "pending", rowsGenerated: 0, totalRows: 100, progress: 0 },
];

const DEMO_SOURCES: DataSource[] = [
  { id: "1", name: "HR Database", type: "postgresql", status: "connected", tables: ["employees", "departments", "salaries"], createdAt: "2024-01-15" },
  { id: "2", name: "Analytics DB", type: "mysql", status: "connected", tables: ["events", "users"], createdAt: "2024-01-10" },
  { id: "3", name: "Legacy System", type: "sqlite", status: "disconnected", createdAt: "2024-01-01" },
];

const INITIAL_STAGES: PipelineStage[] = [
  { id: "connect", name: "Connecting", description: "Establishing database connection", status: "pending", progress: 0 },
  { id: "schema", name: "Analyzing Schema", description: "Discovering tables and columns", status: "pending", progress: 0 },
  { id: "pii", name: "Detecting PII", description: "Identifying sensitive data patterns", status: "pending", progress: 0 },
  { id: "patterns", name: "Learning Patterns", description: "Analyzing data distributions", status: "pending", progress: 0 },
  { id: "relations", name: "Discovering Relations", description: "Mapping foreign key relationships", status: "pending", progress: 0 },
  { id: "train", name: "Training Models", description: "Building generative models", status: "pending", progress: 0 },
  { id: "plan", name: "Planning Generation", description: "Creating execution plan", status: "pending", progress: 0 },
  { id: "generate", name: "Generating Data", description: "Producing synthetic records", status: "pending", progress: 0 },
  { id: "validate", name: "Validating Output", description: "Ensuring quality and privacy", status: "pending", progress: 0 },
];

// Map backend pipeline stage names to frontend stage IDs
const STAGE_MAP: Record<string, string> = {
  connecting: "connect",
  schema_discovery: "schema",
  sensitivity_classification: "pii",
  pattern_analysis: "patterns",
  relationship_mapping: "relations",
  model_training: "train",
  planning: "plan",
  seeding: "generate",
  validation: "validate",
};

export default function Dashboard() {
  const [isDemoMode, setIsDemoMode] = useState(ENV_DEMO_MODE);
  const [stages, setStages] = useState<PipelineStage[]>(ENV_DEMO_MODE ? DEMO_STAGES : INITIAL_STAGES);
  const [tables, setTables] = useState<TableProgressType[]>(ENV_DEMO_MODE ? DEMO_TABLES : []);
  const [sources, setSources] = useState<DataSource[]>(ENV_DEMO_MODE ? DEMO_SOURCES : []);
  const [selectedSource, setSelectedSource] = useState<DataSource | null>(ENV_DEMO_MODE ? DEMO_SOURCES[0] : null);
  const [showVictory, setShowVictory] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [overallProgress, setOverallProgress] = useState(ENV_DEMO_MODE ? 33 : 0);
  const [showAddModal, setShowAddModal] = useState(false);
  const [isAddingSource, setIsAddingSource] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [pipelineStats, setPipelineStats] = useState<{
    tablesAnalyzed: number;
    tablesWithData: number;
    tablesSkipped: number;
    tablesSeeded: number;
    totalRowsGenerated: number;
    skippedTableNames: string[];
  } | null>(null);

  // Fetch sources from API on mount (live mode)
  useEffect(() => {
    if (!isDemoMode) {
      loadSources();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isDemoMode]);

  const loadSources = async () => {
    try {
      const data = await api.listSources();
      const mapped: DataSource[] = data.map((s) => ({
        id: s.id,
        name: s.name,
        type: s.type as DataSource["type"],
        status: (s.status === "connected" ? "connected" : s.status === "error" ? "error" : "disconnected") as DataSource["status"],
        tables: s.tables || [],
        createdAt: s.created_at || "",
      }));
      setSources(mapped);
      if (mapped.length > 0 && !selectedSource) {
        setSelectedSource(mapped[0]);
      }
    } catch (err) {
      console.error("Failed to load sources:", err);
      setStatusMessage("Failed to connect to backend. Check if the server is running.");
    }
  };

  const handleAddSource = async (data: {
    name: string;
    type: string;
    connection: {
      host: string;
      port: number;
      database: string;
      username: string;
      password: string;
      ssl_enabled: boolean;
    };
  }) => {
    setIsAddingSource(true);
    setStatusMessage("");

    try {
      // Create source
      const created = await api.createSource(data);
      setStatusMessage(`Source "${created.name}" created. Testing connection...`);

      // Test connection
      const testResult = await api.testConnection(created.id);

      const newSource: DataSource = {
        id: created.id,
        name: created.name,
        type: created.type as DataSource["type"],
        status: testResult.success ? "connected" : "disconnected",
        tables: testResult.tables || [],
        createdAt: created.created_at || new Date().toISOString(),
      };

      setSources((prev) => [newSource, ...prev]);
      setSelectedSource(newSource);
      setShowAddModal(false);

      if (testResult.success) {
        setStatusMessage(`Connected to "${created.name}" - ${testResult.tables?.length || 0} tables found.`);
      } else {
        setStatusMessage(`Source added but connection failed: ${testResult.error || "Unknown error"}`);
      }
    } catch (err) {
      setStatusMessage(`Error: ${err instanceof Error ? err.message : "Failed to add source"}`);
    } finally {
      setIsAddingSource(false);
    }
  };

  const handleToggleMode = () => {
    const newMode = !isDemoMode;
    setIsDemoMode(newMode);
    if (newMode) {
      // Switch to demo
      setSources(DEMO_SOURCES);
      setSelectedSource(DEMO_SOURCES[0]);
      setStages(DEMO_STAGES);
      setTables(DEMO_TABLES);
      setOverallProgress(33);
    } else {
      // Switch to live
      setSources([]);
      setSelectedSource(null);
      setStages(INITIAL_STAGES);
      setTables([]);
      setOverallProgress(0);
      loadSources();
    }
    setStatusMessage("");
  };

  // Simulate pipeline progress (demo mode)
  const simulatePipeline = useCallback(() => {
    let currentStageIndex = stages.findIndex(s => s.status === "in_progress");
    if (currentStageIndex === -1) {
      currentStageIndex = stages.findIndex(s => s.status === "pending");
      if (currentStageIndex === -1) return;
    }

    const interval = setInterval(() => {
      setStages(prev => {
        const newStages = [...prev];
        const current = newStages[currentStageIndex];

        if (current.progress >= 100) {
          current.status = "completed";
          current.progress = 100;

          const nextIndex = currentStageIndex + 1;
          if (nextIndex < newStages.length) {
            newStages[nextIndex].status = "in_progress";
            currentStageIndex = nextIndex;
          } else {
            clearInterval(interval);
            setIsRunning(false);
            setShowVictory(true);
          }
        } else {
          current.progress = Math.min(100, current.progress + Math.random() * 15);
        }

        const completed = newStages.filter(s => s.status === "completed").length;
        const inProgress = newStages.find(s => s.status === "in_progress");
        const progress = Math.round(
          (completed / newStages.length) * 100 +
          (inProgress ? (inProgress.progress / newStages.length) : 0)
        );
        setOverallProgress(progress);

        return newStages;
      });

      setTables(prev => {
        const newTables = [...prev];
        const inProgressTable = newTables.find(t => t.status === "in_progress");
        if (inProgressTable) {
          inProgressTable.rowsGenerated = Math.min(
            inProgressTable.totalRows,
            inProgressTable.rowsGenerated + Math.floor(Math.random() * 50)
          );
          inProgressTable.progress = Math.round(
            (inProgressTable.rowsGenerated / inProgressTable.totalRows) * 100
          );

          if (inProgressTable.progress >= 100) {
            inProgressTable.status = "completed";
            const nextTable = newTables.find(t => t.status === "pending");
            if (nextTable) {
              nextTable.status = "in_progress";
            }
          }
        }
        return newTables;
      });
    }, 500);

    return () => clearInterval(interval);
  }, [stages]);

  // Poll job status and update UI with real pipeline state
  const pollJobStatus = useCallback((jobId: string) => {
    const interval = setInterval(async () => {
      try {
        const status: PipelineStatusResponse = await api.getJobStatus(jobId);

        // Update pipeline stats
        setPipelineStats({
          tablesAnalyzed: status.total_tables + status.tables_skipped,
          tablesWithData: status.tables_with_data,
          tablesSkipped: status.tables_skipped,
          tablesSeeded: status.tables_completed,
          totalRowsGenerated: status.total_rows_generated,
          skippedTableNames: status.skipped_table_names || [],
        });

        // Update stages from real status
        if (status.stages && status.stages.length > 0) {
          setStages(prev => {
            const newStages = [...prev];
            for (const backendStage of status.stages) {
              const frontendId = STAGE_MAP[backendStage.stage];
              if (!frontendId) continue;
              const idx = newStages.findIndex(s => s.id === frontendId);
              if (idx === -1) continue;

              const stageStatus = backendStage.status === "completed" ? "completed" as const
                : backendStage.status === "in_progress" ? "in_progress" as const
                : backendStage.status === "failed" ? "failed" as const
                : "pending" as const;

              newStages[idx] = {
                ...newStages[idx],
                status: stageStatus,
                progress: backendStage.progress_percent,
              };
            }
            return newStages;
          });
        }

        // Update table progress from seeding stage
        const seedingStage = status.stages?.find(s => s.stage === "seeding");
        if (seedingStage && seedingStage.tables.length > 0) {
          setTables(seedingStage.tables.map(t => ({
            name: t.table_name,
            status: t.status === "completed" ? "completed" as const
              : t.status === "in_progress" ? "in_progress" as const
              : "pending" as const,
            rowsGenerated: t.rows_processed,
            totalRows: t.total_rows,
            progress: t.progress_percent,
          })));
        }

        // Update overall progress
        if (status.stages && status.stages.length > 0) {
          const completed = status.stages.filter(s => s.status === "completed").length;
          setOverallProgress(Math.round((completed / status.stages.length) * 100));
        }

        // Check if pipeline finished
        if (status.overall_status === "completed") {
          clearInterval(interval);
          setIsRunning(false);
          setShowVictory(true);
          setStatusMessage(
            `Generation complete! ${status.tables_completed} tables seeded, ` +
            `${status.total_rows_generated} rows generated.` +
            (status.tables_skipped > 0 ? ` ${status.tables_skipped} empty tables skipped.` : "")
          );
        } else if (status.overall_status === "failed") {
          clearInterval(interval);
          setIsRunning(false);
          setStatusMessage(`Pipeline failed: ${status.error_message || "Unknown error"}`);
        }
      } catch {
        // Status not available yet, keep polling
      }
    }, 2000);

    return () => clearInterval(interval);
  }, []);

  // Start generation (live mode) - calls real API
  const handleStartGenerationLive = async () => {
    if (!selectedSource) return;

    setIsRunning(true);
    setPipelineStats(null);
    setStatusMessage("Starting generation pipeline...");

    // Reset stages
    setStages(INITIAL_STAGES.map((s, i) => i === 0 ? { ...s, status: "in_progress" as const, progress: 10 } : s));
    setOverallProgress(0);
    setTables([]);

    try {
      const result = await api.trainAndSeed({
        source_id: selectedSource.id,
        view_type: "dev_test",
        row_multiplier: 1.0,
      });

      setStatusMessage(`Pipeline started (Job: ${result.job_id}). Generating synthetic data...`);

      // Start polling for real status updates
      pollJobStatus(result.job_id);
    } catch (err) {
      setIsRunning(false);
      setStatusMessage(`Generation failed: ${err instanceof Error ? err.message : "Unknown error"}`);
      setStages(INITIAL_STAGES);
    }
  };

  const handleStartGeneration = () => {
    if (isDemoMode) {
      setIsRunning(true);
      // Reset stages for demo
      setStages(prev => prev.map(s => ({ ...s, status: "pending" as const, progress: 0 })));
      setTables(DEMO_TABLES.map(t => ({ ...t, status: "pending" as const, rowsGenerated: 0, progress: 0 })));
      setOverallProgress(0);
      setTimeout(() => {
        setStages(prev => {
          const newStages = [...prev];
          newStages[0].status = "in_progress";
          return newStages;
        });
        setTables(prev => {
          const newTables = [...prev];
          newTables[0].status = "in_progress";
          return newTables;
        });
        simulatePipeline();
      }, 100);
    } else {
      handleStartGenerationLive();
    }
  };

  const handleCloseVictory = () => {
    setShowVictory(false);
    if (isDemoMode) {
      setStages(DEMO_STAGES.map(s => ({ ...s, status: "pending" as const, progress: 0 })));
      setTables(DEMO_TABLES.map(t => ({ ...t, status: "pending" as const, rowsGenerated: 0, progress: 0 })));
      setOverallProgress(0);
    }
    // In live mode: keep stages, tables, and pipelineStats visible
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Victory Overlay */}
      <VictoryOverlay
        isVisible={showVictory}
        onClose={handleCloseVictory}
        stats={pipelineStats ? {
          tablesSeeded: pipelineStats.tablesSeeded,
          totalRows: pipelineStats.totalRowsGenerated,
          tablesSkipped: pipelineStats.tablesSkipped,
        } : undefined}
      />

      {/* Add Source Modal */}
      <AddSourceModal
        isOpen={showAddModal}
        onClose={() => setShowAddModal(false)}
        onSubmit={handleAddSource}
        isSubmitting={isAddingSource}
      />

      {/* Page header */}
      <div className="mb-8 flex items-start justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gradient">Synthetic Data Generation</h2>
          <p className="text-dark-400 mt-2">
            Generate privacy-preserving synthetic data with differential privacy guarantees
          </p>
        </div>

        {/* Mode toggle */}
        <button
          onClick={handleToggleMode}
          className={`px-3 py-1.5 rounded-full text-xs font-semibold transition-colors ${
            isDemoMode
              ? "bg-warning-500/20 text-warning-400 border border-warning-500/30"
              : "bg-success-500/20 text-success-400 border border-success-500/30"
          }`}
        >
          {isDemoMode ? "DEMO" : "LIVE"}
        </button>
      </div>

      {/* Status message */}
      {statusMessage && (
        <div className="mb-6 px-4 py-3 rounded-lg bg-dark-800 border border-dark-700 text-sm text-dark-300">
          {statusMessage}
        </div>
      )}

      {/* Pipeline stats (shown during/after generation) */}
      {pipelineStats && (
        <div className="mb-6 grid grid-cols-2 md:grid-cols-5 gap-3">
          <div className="px-4 py-3 rounded-lg bg-dark-800 border border-dark-700 text-center">
            <p className="text-lg font-bold text-dark-100">{pipelineStats.tablesAnalyzed}</p>
            <p className="text-xs text-dark-500">Analyzed</p>
          </div>
          <div className="px-4 py-3 rounded-lg bg-dark-800 border border-success-500/30 text-center">
            <p className="text-lg font-bold text-success-400">{pipelineStats.tablesWithData}</p>
            <p className="text-xs text-dark-500">With Data</p>
          </div>
          <div className="px-4 py-3 rounded-lg bg-dark-800 border border-warning-500/30 text-center">
            <p className="text-lg font-bold text-warning-400">{pipelineStats.tablesSkipped}</p>
            <p className="text-xs text-dark-500">Skipped</p>
          </div>
          <div className="px-4 py-3 rounded-lg bg-dark-800 border border-primary-500/30 text-center">
            <p className="text-lg font-bold text-primary-400">{pipelineStats.tablesSeeded}</p>
            <p className="text-xs text-dark-500">Seeded</p>
          </div>
          <div className="px-4 py-3 rounded-lg bg-dark-800 border border-accent-500/30 text-center">
            <p className="text-lg font-bold text-accent-400">{pipelineStats.totalRowsGenerated.toLocaleString()}</p>
            <p className="text-xs text-dark-500">Rows Generated</p>
          </div>
        </div>
      )}

      {/* Stats cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="glass-card p-6 card-hover">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-lg bg-primary-500/20">
              <DatabaseIcon className="w-6 h-6 text-primary-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-dark-100">
                {sources.filter(s => s.status === "connected").length}
              </p>
              <p className="text-sm text-dark-500">Connected Sources</p>
            </div>
          </div>
        </div>

        <div className="glass-card p-6 card-hover">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-lg bg-success-500/20">
              <ShieldCheckIcon className="w-6 h-6 text-success-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-dark-100">k=5, l=3</p>
              <p className="text-sm text-dark-500">Privacy Guarantees</p>
            </div>
          </div>
        </div>

        <div className="glass-card p-6 card-hover">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-lg bg-accent-500/20">
              <ChartBarIcon className="w-6 h-6 text-accent-400" />
            </div>
            <div>
              <p className="text-2xl font-bold text-dark-100">&epsilon;=1.0</p>
              <p className="text-sm text-dark-500">Differential Privacy</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left column - Data Sources */}
        <div className="lg:col-span-1 space-y-4">
          <div className="flex items-center justify-between mb-2">
            <a href="/sources" className="text-lg font-semibold text-dark-200 hover:text-primary-400 transition-colors">
              Data Sources &rsaquo;
            </a>
            <Button
              variant="ghost"
              size="sm"
              leftIcon={<PlusIcon className="w-4 h-4" />}
              onClick={() => {
                if (isDemoMode) {
                  setStatusMessage("Switch to LIVE mode to add real data sources.");
                } else {
                  setShowAddModal(true);
                }
              }}
            >
              Add
            </Button>
          </div>

          <div className="space-y-3">
            {sources.length === 0 && !isDemoMode && (
              <div className="text-center py-8 text-dark-500 text-sm">
                <p>No data sources yet.</p>
                <p className="mt-1">Click &quot;Add&quot; to connect a database.</p>
              </div>
            )}
            {sources.map(source => (
              <DataSourceCard
                key={source.id}
                source={source}
                isSelected={selectedSource?.id === source.id}
                onSelect={setSelectedSource}
              />
            ))}
          </div>

          {/* Generate button */}
          <div className="pt-4">
            <Button
              variant="primary"
              size="lg"
              className="w-full"
              leftIcon={<PlayIcon className="w-5 h-5" />}
              isLoading={isRunning}
              onClick={handleStartGeneration}
              disabled={!selectedSource || isRunning}
            >
              {isRunning ? "Generating..." : "Start Generation"}
            </Button>
          </div>
        </div>

        {/* Middle column - Pipeline Progress */}
        <div className="lg:col-span-1">
          <h3 className="text-lg font-semibold text-dark-200 mb-4">Pipeline Stages</h3>
          <PipelineProgress
            stages={stages}
            currentStage={stages.find(s => s.status === "in_progress")?.id}
            progress={overallProgress}
          />
        </div>

        {/* Right column - Table Progress */}
        <div className="lg:col-span-1">
          <h3 className="text-lg font-semibold text-dark-200 mb-4">Table Status</h3>
          {tables.length > 0 ? (
            <TableProgress tables={tables} />
          ) : (
            <div className="text-center py-8 text-dark-500 text-sm">
              <p>Select a source and start generation to see table progress.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
