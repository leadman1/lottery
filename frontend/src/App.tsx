import { Routes, Route, Navigate } from 'react-router-dom'
import MainLayout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Matches from './pages/Matches'
import Prediction from './pages/Prediction'
import Teams from './pages/Teams'
import DataCollection from './pages/DataCollection'
import MatchDetail from './pages/MatchDetail'
import BetSlipHistory from './pages/BetSlipHistory'
import AccuracyStats from './pages/AccuracyStats'
import LeagueSettings from './pages/LeagueSettings'
import ParlayGenerator from './pages/ParlayGenerator'
import ParlayStats from './pages/ParlayStats'
import DailyParlay from './pages/DailyParlay'
import DoubleParlay from './pages/DoubleParlay'
import ValueDouble from './pages/ValueDouble'
import ValueDoubleV2 from './pages/ValueDoubleV2'
import Backtest from './pages/Backtest'
import LeagueDataCenter from './pages/LeagueDataCenter'
import TeamDetail from './pages/LeagueDataCenter/TeamDetail'
import DataImportPage from './pages/DataImport/DataImportPage'
import { BetSlipProvider } from './contexts/BetSlipContext'

function App() {
  return (
    <BetSlipProvider>
      <Routes>
        <Route path="/" element={<MainLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="matches" element={<Matches />} />
          <Route path="collection" element={<DataCollection />} />
          <Route path="match/:id" element={<MatchDetail />} />
          <Route path="prediction" element={<Prediction />} />
          <Route path="teams" element={<Teams />} />
          <Route path="bet-history" element={<BetSlipHistory />} />
          <Route path="accuracy" element={<AccuracyStats />} />
          <Route path="league-settings" element={<LeagueSettings />} />
          <Route path="parlay" element={<ParlayGenerator />} />
          <Route path="parlay-stats" element={<ParlayStats />} />
          <Route path="daily-parlay" element={<DailyParlay />} />
          <Route path="double-parlay" element={<DoubleParlay />} />
          <Route path="value-double" element={<ValueDouble />} />
          <Route path="value-double-v2" element={<ValueDoubleV2 />} />
          <Route path="backtest" element={<Backtest />} />
          <Route path="league/:leagueCode" element={<LeagueDataCenter />} />
          <Route path="league/:leagueCode/:season" element={<LeagueDataCenter />} />
          <Route path="league/:leagueCode/:season/team/:teamName" element={<TeamDetail />} />
          <Route path="data-import" element={<DataImportPage />} />
        </Route>
      </Routes>
    </BetSlipProvider>
  )
}

export default App