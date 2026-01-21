import { useStore } from '../store'

class WebSocketService {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000

  connect() {
    if (this.ws?.readyState === WebSocket.OPEN) {
      return
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/api/v1/ws/status`

    try {
      this.ws = new WebSocket(wsUrl)

      this.ws.onopen = () => {
        console.log('WebSocket connected')
        this.reconnectAttempts = 0
      }

      this.ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          this.handleMessage(message)
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e)
        }
      }

      this.ws.onclose = () => {
        console.log('WebSocket disconnected')
        this.attemptReconnect()
      }

      this.ws.onerror = (error) => {
        console.error('WebSocket error:', error)
      }
    } catch (error) {
      console.error('Failed to create WebSocket:', error)
      this.attemptReconnect()
    }
  }

  private attemptReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1)
      console.log(`Attempting to reconnect in ${delay}ms...`)
      setTimeout(() => this.connect(), delay)
    }
  }

  private handleMessage(message: any) {
    const { event, data } = message

    switch (event) {
      case 'status_update':
        useStore.getState().updatePipelineStatus(data)
        break

      case 'stage_started':
        console.log(`Stage started: ${data.stage}`)
        break

      case 'stage_completed':
        console.log(`Stage completed: ${data.stage}`)
        break

      case 'stage_failed':
        console.error(`Stage failed: ${data.stage}`, data.error)
        useStore.getState().setError(data.error)
        break

      case 'table_started':
        console.log(`Processing table: ${data.table}`)
        break

      case 'table_progress':
        console.log(`Table progress: ${data.table} - ${data.rows}/${data.total}`)
        break

      case 'table_completed':
        console.log(`Table completed: ${data.table}`)
        break

      case 'sudo_won':
        console.log('SUDO WON!')
        useStore.getState().setShowVictory(true)
        break

      case 'pong':
        // Heartbeat response
        break

      default:
        console.log('Unknown WebSocket event:', event, data)
    }
  }

  subscribe(jobId: string) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(`subscribe:${jobId}`)
    }
  }

  ping() {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send('ping')
    }
  }

  disconnect() {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }
}

export const wsService = new WebSocketService()
export default wsService
