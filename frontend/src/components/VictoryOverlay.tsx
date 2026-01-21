import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Trophy, Sparkles, X } from 'lucide-react'
import { useStore } from '../store'

export function VictoryOverlay() {
  const { showVictory, setShowVictory, pipelineStatus } = useStore()
  const [confetti, setConfetti] = useState<Array<{ id: number; color: string; left: string; delay: number }>>([])

  useEffect(() => {
    if (showVictory) {
      // Generate confetti
      const colors = ['#6366f1', '#8b5cf6', '#a855f7', '#ec4899', '#10b981', '#f59e0b']
      const newConfetti = Array.from({ length: 50 }, (_, i) => ({
        id: i,
        color: colors[Math.floor(Math.random() * colors.length)],
        left: `${Math.random() * 100}%`,
        delay: Math.random() * 2,
      }))
      setConfetti(newConfetti)

      // Auto-dismiss after 10 seconds
      const timer = setTimeout(() => {
        setShowVictory(false)
      }, 10000)

      return () => clearTimeout(timer)
    }
  }, [showVictory, setShowVictory])

  return (
    <AnimatePresence>
      {showVictory && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-lg"
        >
          {/* Confetti */}
          {confetti.map((piece) => (
            <motion.div
              key={piece.id}
              className="absolute top-0 w-3 h-3 rounded-sm"
              style={{
                left: piece.left,
                backgroundColor: piece.color,
              }}
              initial={{ y: -20, rotate: 0, opacity: 1 }}
              animate={{
                y: '100vh',
                rotate: 720,
                opacity: 0,
              }}
              transition={{
                duration: 3,
                delay: piece.delay,
                ease: 'easeOut',
              }}
            />
          ))}

          {/* Victory Content */}
          <motion.div
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ type: 'spring', duration: 0.5 }}
            className="relative text-center"
          >
            {/* Close button */}
            <button
              onClick={() => setShowVictory(false)}
              className="absolute -top-4 -right-4 p-2 rounded-full bg-dark-700 hover:bg-dark-600 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>

            {/* Trophy */}
            <motion.div
              animate={{
                y: [0, -10, 0],
                rotate: [0, 5, -5, 0],
              }}
              transition={{
                duration: 2,
                repeat: Infinity,
                repeatType: 'reverse',
              }}
              className="mb-8"
            >
              <div className="relative inline-block">
                <Trophy className="w-32 h-32 text-amber-400" />
                <motion.div
                  animate={{ scale: [1, 1.2, 1], opacity: [0.5, 1, 0.5] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                  className="absolute inset-0 flex items-center justify-center"
                >
                  <Sparkles className="w-16 h-16 text-amber-300" />
                </motion.div>
              </div>
            </motion.div>

            {/* Text */}
            <motion.h1
              initial={{ y: 20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: 0.3 }}
              className="text-6xl font-bold mb-4"
            >
              <span className="gradient-text glow-text">SUDO WON!</span>
            </motion.h1>

            <motion.p
              initial={{ y: 20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: 0.5 }}
              className="text-xl text-gray-400 mb-8"
            >
              Synthetic data generation complete!
            </motion.p>

            {/* Stats */}
            {pipelineStatus && (
              <motion.div
                initial={{ y: 20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.7 }}
                className="flex justify-center gap-8"
              >
                <div className="glass rounded-xl px-6 py-4">
                  <div className="text-3xl font-bold text-accent-primary">
                    {pipelineStatus.total_tables}
                  </div>
                  <div className="text-sm text-gray-500">Tables</div>
                </div>
                <div className="glass rounded-xl px-6 py-4">
                  <div className="text-3xl font-bold text-accent-success">
                    {pipelineStatus.total_rows_generated.toLocaleString()}
                  </div>
                  <div className="text-sm text-gray-500">Rows Generated</div>
                </div>
              </motion.div>
            )}

            {/* Action */}
            <motion.button
              initial={{ y: 20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: 0.9 }}
              onClick={() => setShowVictory(false)}
              className="mt-8 px-8 py-3 bg-gradient-to-r from-accent-primary to-accent-secondary rounded-xl font-semibold hover:opacity-90 transition-opacity"
            >
              View Results
            </motion.button>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
