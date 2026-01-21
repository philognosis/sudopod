import { ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Database, Home, Layers, Zap } from 'lucide-react'
import { VictoryOverlay } from './VictoryOverlay'

interface LayoutProps {
  children: ReactNode
}

export function Layout({ children }: LayoutProps) {
  const location = useLocation()

  const navItems = [
    { path: '/', label: 'Dashboard', icon: Home },
    { path: '/sources', label: 'Data Sources', icon: Database },
    { path: '/jobs', label: 'Jobs', icon: Layers },
  ]

  return (
    <div className="min-h-screen flex">
      {/* Sidebar */}
      <aside className="w-64 glass-strong border-r border-white/5 flex flex-col">
        {/* Logo */}
        <div className="p-6 border-b border-white/5">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-accent-primary to-accent-secondary flex items-center justify-center shadow-lg shadow-accent-primary/20">
              <Zap className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold gradient-text">Sudopod</h1>
              <p className="text-xs text-gray-500">Synthetix Foundry</p>
            </div>
          </Link>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4">
          <ul className="space-y-2">
            {navItems.map((item) => {
              const isActive = location.pathname === item.path
              const Icon = item.icon

              return (
                <li key={item.path}>
                  <Link
                    to={item.path}
                    className={`
                      flex items-center gap-3 px-4 py-3 rounded-xl transition-all
                      ${isActive
                        ? 'bg-accent-primary/20 text-accent-primary border border-accent-primary/30'
                        : 'text-gray-400 hover:text-white hover:bg-dark-600'
                      }
                    `}
                  >
                    <Icon className="w-5 h-5" />
                    <span className="font-medium">{item.label}</span>
                  </Link>
                </li>
              )
            })}
          </ul>
        </nav>

        {/* Footer */}
        <div className="p-4 border-t border-white/5">
          <div className="glass rounded-xl p-4">
            <p className="text-xs text-gray-500 mb-2">Version 1.0.0</p>
            <p className="text-xs text-gray-600">
              Sovereign Data Engineering
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col">
        {/* Top Bar */}
        <header className="h-16 glass-strong border-b border-white/5 flex items-center px-6">
          <div className="flex-1">
            <h2 className="text-lg font-semibold text-gray-200">
              {navItems.find(item => item.path === location.pathname)?.label || 'Sudopod'}
            </h2>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 text-sm text-gray-400">
              <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              System Online
            </div>
          </div>
        </header>

        {/* Page Content */}
        <div className="flex-1 overflow-auto p-6">
          {children}
        </div>
      </main>

      {/* Victory Overlay */}
      <VictoryOverlay />
    </div>
  )
}
