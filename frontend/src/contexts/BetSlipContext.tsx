import { createContext, useContext, useState, useCallback, ReactNode } from 'react'
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

interface Selection {
  id: number
  match_id: number
  match_info: {
    league: string
    round: string
    match_time: string
    home_team: string
    away_team: string
    home_score: number | null
    away_score: number | null
    status: string
  }
  bet_type: string
  odds: number
  selection_group?: string
}

interface BetSlip {
  id: number
  name: string
  stake: number
  unit_price: number
  status: string
  selections_count: number
  total_bets: number
  total_odds: number | null
  min_odds: number | null
  max_odds: number | null
  potential_win_min: number | null
  potential_win_max: number | null
  notes: string | null
  selections: Selection[]
  created_at: string
}

interface BetSlipContextType {
  slip: BetSlip | null
  loading: boolean
  refresh: () => Promise<void>
  addSelection: (matchId: number, betType: string) => Promise<boolean>
  clearSlip: () => Promise<void>
}

const BetSlipContext = createContext<BetSlipContextType | null>(null)

export function BetSlipProvider({ children }: { children: ReactNode }) {
  const [slip, setSlip] = useState<BetSlip | null>(null)
  const [loading, setLoading] = useState(false)

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/bet-slips?status=pending')
      if (data && data.length > 0) {
        setSlip(data[0])
      } else {
        setSlip(null)
      }
    } catch {
      setSlip(null)
    } finally {
      setLoading(false)
    }
  }, [])

  const addSelection = useCallback(async (matchId: number, betType: string): Promise<boolean> => {
    try {
      const { data } = await api.post('/bet-slips/quick-add', null, {
        params: { match_id: matchId, bet_type: betType }
      })
      setSlip(data)
      return true
    } catch {
      return false
    }
  }, [])

  const clearSlip = useCallback(async () => {
    try {
      await api.delete('/bet-slips/clear-all')
      setSlip(null)
    } catch {
      // ignore
    }
  }, [])

  return (
    <BetSlipContext.Provider value={{ slip, loading, refresh, addSelection, clearSlip }}>
      {children}
    </BetSlipContext.Provider>
  )
}

export function useBetSlip() {
  const context = useContext(BetSlipContext)
  if (!context) {
    throw new Error('useBetSlip must be used within BetSlipProvider')
  }
  return context
}
