import { create } from 'zustand'

// Types
export interface DataSource {
  id: string
  name: string
  type: string
  tables: string[]
  created_at: string
  is_active: boolean
}

export interface TableStatus {
  table_name: string
  status: 'pending' | 'starting' | 'in_progress' | 'completed' | 'failed'
  rows_processed: number
  total_rows: number
  progress_percent: number
}

export interface StageProgress {
  stage: string
  status: 'pending' | 'starting' | 'in_progress' | 'completed' | 'failed'
  progress_percent: number
  message: string
  tables: TableStatus[]
}

export interface PipelineStatus {
  job_id: string
  source_id: string
  source_name: string
  overall_status: 'pending' | 'starting' | 'in_progress' | 'completed' | 'failed'
  current_stage: string
  stages: StageProgress[]
  total_tables: number
  tables_completed: number
  total_rows_generated: number
  sudo_won: boolean
  error_message?: string
}

export interface Job {
  id: string
  source_id: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'
  pipeline_status?: PipelineStatus
  created_at: string
  started_at?: string
  completed_at?: string
}

interface AppState {
  // Data Sources
  dataSources: DataSource[]
  selectedSource: DataSource | null
  selectedTables: string[]

  // Jobs
  jobs: Job[]
  activeJob: Job | null
  pipelineStatus: PipelineStatus | null

  // UI State
  isLoading: boolean
  error: string | null
  showVictory: boolean

  // Actions
  setDataSources: (sources: DataSource[]) => void
  addDataSource: (source: DataSource) => void
  removeDataSource: (id: string) => void
  selectSource: (source: DataSource | null) => void
  setSelectedTables: (tables: string[]) => void

  setJobs: (jobs: Job[]) => void
  addJob: (job: Job) => void
  setActiveJob: (job: Job | null) => void
  updatePipelineStatus: (status: PipelineStatus) => void

  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  setShowVictory: (show: boolean) => void
}

export const useStore = create<AppState>((set) => ({
  // Initial state
  dataSources: [],
  selectedSource: null,
  selectedTables: [],
  jobs: [],
  activeJob: null,
  pipelineStatus: null,
  isLoading: false,
  error: null,
  showVictory: false,

  // Actions
  setDataSources: (sources) => set({ dataSources: sources }),
  addDataSource: (source) => set((state) => ({
    dataSources: [...state.dataSources, source]
  })),
  removeDataSource: (id) => set((state) => ({
    dataSources: state.dataSources.filter(s => s.id !== id)
  })),
  selectSource: (source) => set({ selectedSource: source }),
  setSelectedTables: (tables) => set({ selectedTables: tables }),

  setJobs: (jobs) => set({ jobs }),
  addJob: (job) => set((state) => ({
    jobs: [job, ...state.jobs]
  })),
  setActiveJob: (job) => set({ activeJob: job }),
  updatePipelineStatus: (status) => set((state) => ({
    pipelineStatus: status,
    activeJob: state.activeJob ? {
      ...state.activeJob,
      pipeline_status: status
    } : null,
    showVictory: status.sudo_won
  })),

  setLoading: (loading) => set({ isLoading: loading }),
  setError: (error) => set({ error }),
  setShowVictory: (show) => set({ showVictory: show }),
}))
