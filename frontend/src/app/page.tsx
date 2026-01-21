"use client";

import { useState, useCallback } from "react";
import PipelineProgress from "@/components/PipelineProgress";
import TableProgress from "@/components/TableProgress";
import VictoryOverlay from "@/components/VictoryOverlay";
import DataSourceCard from "@/components/DataSourceCard";
import Button from "@/components/Button";
import {
  DatabaseIcon,
  ShieldCheckIcon,
  ChartBarIcon,
  PlayIcon,
  PlusIcon,
} from "@/components/Icons";
import type {
  PipelineStage,
  TableProgress as TableProgressType,
  DataSource,
} from "@/types";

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

export default function Dashboard() {
  const [stages, setStages] = useState<PipelineStage[]>(DEMO_STAGES);
  const [tables, setTables] = useState<TableProgressType[]>(DEMO_TABLES);
  const [sources] = useState<DataSource[]>(DEMO_SOURCES);
  const [selectedSource, setSelectedSource] = useState<DataSource | null>(DEMO_SOURCES[0]);
  const [showVictory, setShowVictory] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [overallProgress, setOverallProgress] = useState(33);

  // Simulate pipeline progress
  const simulatePipeline = useCallback(() => {
    let currentStageIndex = stages.findIndex(s => s.status === "in_progress");
    if (currentStageIndex === -1) {
      currentStageIndex = stages.findIndex(s => s.status === "pending");
      if (currentStageIndex === -1) return; // All done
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
            // All stages complete
            clearInterval(interval);
            setIsRunning(false);
            setShowVictory(true);
          }
        } else {
          current.progress = Math.min(100, current.progress + Math.random() * 15);
        }

        // Calculate overall progress
        const completed = newStages.filter(s => s.status === "completed").length;
        const inProgress = newStages.find(s => s.status === "in_progress");
        const progress = Math.round(
          (completed / newStages.length) * 100 +
          (inProgress ? (inProgress.progress / newStages.length) : 0)
        );
        setOverallProgress(progress);

        return newStages;
      });

      // Also update table progress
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

  const handleStartGeneration = () => {
    setIsRunning(true);
    simulatePipeline();
  };

  const handleCloseVictory = () => {
    setShowVictory(false);
    // Reset demo
    setStages(DEMO_STAGES.map(s => ({ ...s, status: "pending" as const, progress: 0 })));
    setTables(DEMO_TABLES.map(t => ({ ...t, status: "pending" as const, rowsGenerated: 0, progress: 0 })));
    setOverallProgress(0);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Victory Overlay */}
      <VictoryOverlay isVisible={showVictory} onClose={handleCloseVictory} />

      {/* Page header */}
      <div className="mb-8">
        <h2 className="text-3xl font-bold text-gradient">Synthetic Data Generation</h2>
        <p className="text-dark-400 mt-2">
          Generate privacy-preserving synthetic data with differential privacy guarantees
        </p>
      </div>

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
              <p className="text-2xl font-bold text-dark-100">ε=1.0</p>
              <p className="text-sm text-dark-500">Differential Privacy</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left column - Data Sources */}
        <div className="lg:col-span-1 space-y-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-lg font-semibold text-dark-200">Data Sources</h3>
            <Button variant="ghost" size="sm" leftIcon={<PlusIcon className="w-4 h-4" />}>
              Add
            </Button>
          </div>

          <div className="space-y-3">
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
          <TableProgress tables={tables} />
        </div>
      </div>
    </div>
  );
}
