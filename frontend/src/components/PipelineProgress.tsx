import { motion } from 'framer-motion'
import {
  Link2, Search, GitBranch, Shield, Brain, Settings, Database, CheckCircle,
  Circle, Loader2, AlertCircle, ChevronDown, ChevronRight
} from 'lucide-react'
import { useState } from 'react'
import { PipelineStatus, StageProgress, TableStatus } from '../store'

interface PipelineProgressProps {
  status: PipelineStatus
}

const STAGE_CONFIG: Record<string, { icon: typeof Link2; label: string }> = {
  connecting: { icon: Link2, label: 'Connecting' },
  schema_discovery: { icon: Search, label: 'Schema Discovery' },
  pattern_analysis: { icon: GitBranch, label: 'Pattern Analysis' },
  relationship_mapping: { icon: GitBranch, label: 'Relationship Mapping' },
  sensitivity_classification: { icon: Shield, label: 'Sensitivity Classification' },
  model_training: { icon: Brain, label: 'Model Training' },
  planning: { icon: Settings, label: 'Planning' },
  seeding: { icon: Database, label: 'Seeding' },
  validation: { icon: CheckCircle, label: 'Validation' },
  completed: { icon: CheckCircle, label: 'Completed' },
}

function getStatusIcon(status: string) {
  switch (status) {
    case 'completed':
      return <CheckCircle className="w-5 h-5 text-emerald-400" />
    case 'in_progress':
      return <Loader2 className="w-5 h-5 text-amber-400 animate-spin" />
    case 'starting':
      return <Circle className="w-5 h-5 text-blue-400 animate-pulse" />
    case 'failed':
      return <AlertCircle className="w-5 h-5 text-red-400" />
    default:
      return <Circle className="w-5 h-5 text-gray-600" />
  }
}

function getStatusClass(status: string) {
  switch (status) {
    case 'completed':
      return 'border-emerald-400/30 bg-emerald-400/5'
    case 'in_progress':
      return 'border-amber-400/30 bg-amber-400/5 glow-border'
    case 'starting':
      return 'border-blue-400/30 bg-blue-400/5'
    case 'failed':
      return 'border-red-400/30 bg-red-400/5'
    default:
      return 'border-gray-700 bg-dark-800/50'
  }
}

function StageCard({ stage, isActive }: { stage: StageProgress; isActive: boolean }) {
  const [expanded, setExpanded] = useState(isActive)
  const config = STAGE_CONFIG[stage.stage] || { icon: Circle, label: stage.stage }
  const Icon = config.icon

  const hasTables = stage.tables && stage.tables.length > 0

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      className={`
        rounded-xl border transition-all duration-300
        ${getStatusClass(stage.status)}
      `}
    >
      <div
        className={`p-4 ${hasTables ? 'cursor-pointer' : ''}`}
        onClick={() => hasTables && setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          {getStatusIcon(stage.status)}

          <div className="flex-1">
            <div className="flex items-center gap-2">
              <Icon className="w-4 h-4 text-gray-400" />
              <span className="font-medium">{config.label}</span>
            </div>
            {stage.message && (
              <p className="text-sm text-gray-500 mt-1">{stage.message}</p>
            )}
          </div>

          {stage.status === 'in_progress' && (
            <div className="text-sm font-mono text-amber-400">
              {Math.round(stage.progress_percent)}%
            </div>
          )}

          {hasTables && (
            <button className="p-1">
              {expanded ? (
                <ChevronDown className="w-4 h-4 text-gray-500" />
              ) : (
                <ChevronRight className="w-4 h-4 text-gray-500" />
              )}
            </button>
          )}
        </div>

        {/* Progress bar */}
        {stage.status === 'in_progress' && (
          <div className="mt-3 h-1.5 bg-dark-700 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-amber-400 to-amber-500 progress-bar"
              initial={{ width: 0 }}
              animate={{ width: `${stage.progress_percent}%` }}
              transition={{ duration: 0.3 }}
            />
          </div>
        )}
      </div>

      {/* Tables dropdown */}
      {expanded && hasTables && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: 'auto', opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          className="border-t border-white/5 px-4 py-3 space-y-2"
        >
          {stage.tables.map((table: TableStatus) => (
            <TableRow key={table.table_name} table={table} />
          ))}
        </motion.div>
      )}
    </motion.div>
  )
}

function TableRow({ table }: { table: TableStatus }) {
  return (
    <div className="flex items-center gap-3 text-sm">
      <div className="w-4 h-4 flex items-center justify-center">
        {getStatusIcon(table.status)}
      </div>
      <span className="flex-1 font-mono text-gray-400">{table.table_name}</span>
      {table.status === 'in_progress' && (
        <span className="text-xs text-gray-500">
          {table.rows_processed.toLocaleString()} / {table.total_rows.toLocaleString()}
        </span>
      )}
      {table.status === 'completed' && (
        <span className="text-xs text-emerald-400">
          {table.total_rows.toLocaleString()} rows
        </span>
      )}
    </div>
  )
}

export function PipelineProgress({ status }: PipelineProgressProps) {
  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Pipeline Progress</h3>
          <p className="text-sm text-gray-500">
            Source: {status.source_name}
          </p>
        </div>
        <div className="text-right">
          <div className="text-2xl font-bold gradient-text">
            {status.tables_completed} / {status.total_tables}
          </div>
          <div className="text-sm text-gray-500">tables completed</div>
        </div>
      </div>

      {/* Overall progress */}
      <div className="glass rounded-xl p-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-gray-400">Overall Progress</span>
          <span className="text-sm font-mono text-accent-primary">
            {Math.round((status.tables_completed / status.total_tables) * 100 || 0)}%
          </span>
        </div>
        <div className="h-2 bg-dark-700 rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-gradient-to-r from-accent-primary to-accent-secondary"
            initial={{ width: 0 }}
            animate={{ width: `${(status.tables_completed / status.total_tables) * 100 || 0}%` }}
            transition={{ duration: 0.5 }}
          />
        </div>
        <div className="mt-2 text-sm text-gray-500">
          {status.total_rows_generated.toLocaleString()} rows generated
        </div>
      </div>

      {/* Stages */}
      <div className="space-y-3">
        {status.stages.map((stage) => (
          <StageCard
            key={stage.stage}
            stage={stage}
            isActive={stage.stage === status.current_stage}
          />
        ))}
      </div>

      {/* Error message */}
      {status.error_message && (
        <div className="glass rounded-xl p-4 border border-red-400/30 bg-red-400/5">
          <div className="flex items-center gap-2 text-red-400">
            <AlertCircle className="w-5 h-5" />
            <span className="font-medium">Error</span>
          </div>
          <p className="mt-2 text-sm text-gray-400">{status.error_message}</p>
        </div>
      )}
    </div>
  )
}
