/**
 * 历史数据规律分析页面
 */
import { useState, useEffect, useCallback } from 'react'
import {
  Card, Row, Col, Select, InputNumber, Button, Table, Tag, Space,
  Statistic, Progress, Tooltip, Divider, Empty, Spin, Modal, Alert, message,
} from 'antd'
import {
  BarChartOutlined, FilterOutlined, ThunderboltOutlined,
  TrophyOutlined, AimOutlined, ReloadOutlined, RobotOutlined,
  FireOutlined, AlertOutlined, TrophyFilled,
} from '@ant-design/icons'
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

interface LeagueInfo {
  id: string
  name: string
  country: string
  total_matches: number
  seasons: string
}

interface Filters {
  seasons: number[]
  teams: string[]
  handicaps: number[]
  league: { code: string; full_name: string; country: string; lambda_0: number; over2_5_pct: number } | null
  total_matches: number
}

interface MatchRecord {
  id: number
  season: string
  match_date: string
  home_team: string
  away_team: string
  score_home: number
  score_away: number
  odd_home: number
  odd_draw: number
  odd_away: number
  ht_result: string | null
  ah_handicap: number | null
  ah_home_odds: number | null
  ah_away_odds: number | null
  p_over_25: number | null
  p_under_25: number | null
}

interface StatsData {
  total: number
  direction: {
    home_win: { count: number; rate: number }
    draw: { count: number; rate: number }
    away_win: { count: number; rate: number }
  }
  asian_handicap: Array<{
    handicap: number; total: number
    upper: number; lower: number; push: number
    upper_rate: number; lower_rate: number; push_rate: number
  }>
  over_under: {
    over_25: { count: number; rate: number }
    under_25: { count: number; rate: number }
    avg_goals: number
  }
  halftime: {
    home: { count: number; rate: number }
    draw: { count: number; rate: number }
    away: { count: number; rate: number }
    total: number
  }
  goals_distribution: Array<{ goals: number; count: number; rate: number }>
}

interface OddsDist {
  range: string
  range_min: number
  range_max: number
  count: number
  wins: number
  actual_rate: number
  implied_rate: number
  deviation: number
}

// 联赛特点数据 (key为中文文件夹名，与后端scan_leagues一致)
const LEAGUE_FEATURES: Record<string, {
  icon: React.ReactNode
  color: string
  features: Array<{
    title: string
    description: string
    tags: Array<{ text: string; color: string }>
    strategies: Array<{ type: 'value' | 'warning'; text: string }>
  }>
}> = {
  '荷乙': {
    icon: <FireOutlined style={{ color: '#fa8c16' }} />,
    color: '#fff7e6',
    features: [
      {
        title: '冷门频发',
        description: '主队低赔时被爆冷概率高达20.7%，需警惕',
        tags: [{ text: '冷门率高', color: 'red' }, { text: '20.7%', color: 'gold' }],
        strategies: [{ type: 'warning', text: '主队赔率<2.0时慎选主胜' }]
      },
      {
        title: '高赔客胜值得关注',
        description: '客胜赔率>2.5时命中率52.3%，接近一半',
        tags: [{ text: '高赔客胜', color: 'blue' }, { text: '52.3%命中率', color: 'gold' }],
        strategies: [{ type: 'value', text: '客队赔率>2.5时可适当关注' }]
      },
      {
        title: '赔率倒转主队难胜',
        description: '赔率从主变客热门时，主胜率仅28.9%',
        tags: [{ text: '赔率倒转', color: 'orange' }, { text: '主胜28.9%', color: 'red' }],
        strategies: [{ type: 'warning', text: '赔率倒转时应选择客队方向' }]
      },
      {
        title: '半场逆转较难',
        description: '半场落后时逆转概率11.7%，相对较低',
        tags: [{ text: '逆转难', color: 'default' }, { text: '11.7%', color: 'gold' }],
        strategies: [{ type: 'value', text: '半场落后时追主队需谨慎' }]
      },
    ]
  },
  '荷甲': {
    icon: <TrophyFilled style={{ color: '#f5222d' }} />,
    color: '#fff1f0',
    features: [
      {
        title: '主场优势明显',
        description: '低赔主胜命中率高达75.8%，赔率下降时主胜更稳',
        tags: [{ text: '低赔主胜', color: 'green' }, { text: '75.8%命中率', color: 'gold' }],
        strategies: [{ type: 'value', text: '主队赔率<1.5时，主胜命中率75%+' }]
      },
      {
        title: '客队高赔易出',
        description: '客胜赔率>2.5时命中率56.1%，值得重点关注',
        tags: [{ text: '高赔客胜', color: 'blue' }, { text: '56.1%命中率', color: 'gold' }],
        strategies: [{ type: 'value', text: '客队赔率>2.5时可考虑客胜' }]
      },
      {
        title: '冷门概率较低',
        description: '主队低赔时被爆冷概率仅13.3%，比荷乙稳定',
        tags: [{ text: '冷门率低', color: 'green' }, { text: '13.3%', color: 'default' }],
        strategies: [{ type: 'warning', text: '赔率上升时冷门概率升至16.9%' }]
      },
      {
        title: '半场领先优势大',
        description: '半场领先后夺冠概率79.4%，逆转概率仅9.6%',
        tags: [{ text: '领先稳', color: 'green' }, { text: '79.4%', color: 'gold' }],
        strategies: [{ type: 'value', text: '半场主队领先可追主胜' }]
      },
    ]
  },
  '法甲': {
    icon: <TrophyFilled style={{ color: '#1a73e8' }} />,
    color: '#e8f0fe',
    features: [
      {
        title: '主场优势稳定',
        description: '法甲主场胜率约46%，主场优势较为明显',
        tags: [{ text: '主场优势', color: 'blue' }, { text: '46%', color: 'gold' }],
        strategies: [{ type: 'value', text: '主队赔率<2.0时可关注主胜' }]
      },
      {
        title: '小球联赛特征',
        description: '法甲以防守见长，场均进球约2.5个',
        tags: [{ text: '小球联赛', color: 'cyan' }, { text: '2.5球/场', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分<2.5的小球选项值得关注' }]
      },
      {
        title: '平局较多',
        description: '法甲平局率约28%，位居五大联赛前列',
        tags: [{ text: '平局率高', color: 'orange' }, { text: '28%', color: 'gold' }],
        strategies: [{ type: 'value', text: '赔率接近时可考虑平局选项' }]
      },
      {
        title: '豪门统治力强',
        description: '巴黎、里昂等豪门客场胜率较高',
        tags: [{ text: '豪门稳定', color: 'purple' }, { text: 'PSG强势', color: 'gold' }],
        strategies: [{ type: 'value', text: '豪门客场让球时上盘值得关注' }]
      },
    ]
  },
  '法乙': {
    icon: <FireOutlined style={{ color: '#ff6b35' }} />,
    color: '#fff5f0',
    features: [
      {
        title: '主场优势突出',
        description: '法乙主场胜率约44%，主场优势明显',
        tags: [{ text: '主场优势', color: 'orange' }, { text: '44%', color: 'gold' }],
        strategies: [{ type: 'value', text: '主场低赔时主胜值得关注' }]
      },
      {
        title: '进攻效率较低',
        description: '法乙场均进球约2.3个，小球率较高',
        tags: [{ text: '小球联赛', color: 'cyan' }, { text: '2.3球/场', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分<2.5的小球选项可关注' }]
      },
      {
        title: '冷门较多',
        description: '低级别联赛冷门频发，需注意防范',
        tags: [{ text: '冷门率高', color: 'red' }, { text: '不可小视', color: 'gold' }],
        strategies: [{ type: 'warning', text: '谨慎投注低赔方，单选风险大' }]
      },
      {
        title: '平局保守',
        description: '法乙平局率约26%，中游球队多保守',
        tags: [{ text: '平局较多', color: 'default' }, { text: '26%', color: 'gold' }],
        strategies: [{ type: 'value', text: '赔率均衡时可关注平局' }]
      },
    ]
  },
  '日职': {
    icon: <TrophyFilled style={{ color: '#d4380d' }} />,
    color: '#fff2e8',
    features: [
      {
        title: '技术流风格',
        description: '日职以技术流著称，地面配合较多',
        tags: [{ text: '技术流', color: 'red' }, { text: '配合型', color: 'gold' }],
        strategies: [{ type: 'value', text: '主场技术型球队可关注胜平' }]
      },
      {
        title: '主场优势适中',
        description: '日职主场胜率约47%，主场优势较为稳定',
        tags: [{ text: '主场优势', color: 'orange' }, { text: '47%', color: 'gold' }],
        strategies: [{ type: 'value', text: '主队赔率<2.0时主胜值得关注' }]
      },
      {
        title: '小球联赛',
        description: '日职场均进球约2.5-2.7个，小球率较高',
        tags: [{ text: '小球联赛', color: 'cyan' }, { text: '2.5-2.7球/场', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分<2.5的小球选项可关注' }]
      },
      {
        title: '平局概率中等',
        description: '日职平局率约25-27%，有一定投注价值',
        tags: [{ text: '平局率中等', color: 'default' }, { text: '25-27%', color: 'gold' }],
        strategies: [{ type: 'value', text: '赔率接近时可关注平局' }]
      },
    ]
  },
  '日职乙': {
    icon: <FireOutlined style={{ color: '#fa541c' }} />,
    color: '#fff7e6',
    features: [
      {
        title: '主场优势明显',
        description: '日职乙主场胜率约44-46%，主场优势突出',
        tags: [{ text: '主场优势', color: 'orange' }, { text: '44-46%', color: 'gold' }],
        strategies: [{ type: 'value', text: '主场低赔时主胜值得关注' }]
      },
      {
        title: '进攻效率一般',
        description: '日职乙场均进球约2.3-2.5个，小球较多',
        tags: [{ text: '小球联赛', color: 'cyan' }, { text: '2.3-2.5球/场', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分<2.5的小球选项可关注' }]
      },
      {
        title: '冷门频发',
        description: '日职乙作为次级联赛，冷门概率较高',
        tags: [{ text: '冷门率高', color: 'red' }, { text: '次级联赛', color: 'gold' }],
        strategies: [{ type: 'warning', text: '谨慎投注低赔方，单选风险大' }]
      },
      {
        title: '平局较多',
        description: '日职乙平局率约26-28%，中游球队多保守',
        tags: [{ text: '平局较多', color: 'default' }, { text: '26-28%', color: 'gold' }],
        strategies: [{ type: 'value', text: '赔率均衡时可关注平局' }]
      },
    ]
  },
  '英联杯': {
    icon: <TrophyFilled style={{ color: '#722ed1' }} />,
    color: '#f9f0ff',
    features: [
      {
        title: '豪门主场强势',
        description: '英超强队参加杯赛时主场优势明显',
        tags: [{ text: '豪门主场', color: 'purple' }, { text: '杯赛特殊', color: 'gold' }],
        strategies: [{ type: 'value', text: '豪门主场对阵低级别球队时可关注主胜' }]
      },
      {
        title: '冷门时有发生',
        description: '低级别球队爆冷击败英超球队时有发生',
        tags: [{ text: '冷门可能', color: 'red' }, { text: '重视', color: 'gold' }],
        strategies: [{ type: 'warning', text: '豪门客场对阵低级别球队时需谨慎' }]
      },
      {
        title: '小球偏多',
        description: '杯赛风格保守，小球率较高',
        tags: [{ text: '小球联赛', color: 'cyan' }, { text: '保守风格', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分<2.5的小球选项可关注' }]
      },
      {
        title: '加时赛常见',
        description: '淘汰赛阶段平局后加时赛概率较高',
        tags: [{ text: '加时赛', color: 'orange' }, { text: '淘汰赛', color: 'gold' }],
        strategies: [{ type: 'warning', text: '淘汰赛投注需注意赛果判定规则' }]
      },
    ]
  },
  '巴西甲': {
    icon: <TrophyFilled style={{ color: '#52c41a' }} />,
    color: '#f6ffed',
    features: [
      {
        title: '主场优势明显',
        description: '巴西甲主场胜率约50-55%，主场优势突出',
        tags: [{ text: '主场优势', color: 'green' }, { text: '50-55%', color: 'gold' }],
        strategies: [{ type: 'value', text: '主场低赔时主胜值得关注' }]
      },
      {
        title: '进攻型联赛',
        description: '巴西甲以进攻见长，场均进球约2.7-3.0个',
        tags: [{ text: '进攻联赛', color: 'red' }, { text: '2.7-3.0球/场', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分>2.5的大球选项可关注' }]
      },
      {
        title: '平局率适中',
        description: '巴西甲平局率约25-28%，相对均衡',
        tags: [{ text: '平局适中', color: 'default' }, { text: '25-28%', color: 'gold' }],
        strategies: [{ type: 'value', text: '赔率均衡时可关注平局' }]
      },
      {
        title: '冷门时有发生',
        description: '中小球队经常给传统强队制造麻烦',
        tags: [{ text: '冷门可能', color: 'orange' }, { text: '中小球队', color: 'gold' }],
        strategies: [{ type: 'warning', text: '豪门客场对阵中游球队时需谨慎' }]
      },
    ]
  },
  '巴西杯': {
    icon: <TrophyFilled style={{ color: '#faad14' }} />,
    color: '#fffbe6',
    features: [
      {
        title: '主场优势显著',
        description: '巴西杯主场胜率约55-60%，两回合制比赛主场尤为重要',
        tags: [{ text: '主场优势', color: 'gold' }, { text: '55-60%', color: 'gold' }],
        strategies: [{ type: 'value', text: '首回合主场作战球队值得关注' }]
      },
      {
        title: '强弱分明',
        description: '巴西杯对阵双方实力差距通常较大',
        tags: [{ text: '强弱分明', color: 'blue' }, { text: '杯赛特点', color: 'gold' }],
        strategies: [{ type: 'value', text: '强队客场对阵低级别球队时可关注主队受让盘口' }]
      },
      {
        title: '小球偏多',
        description: '杯赛风格相对保守，小球率较高',
        tags: [{ text: '小球联赛', color: 'cyan' }, { text: '保守风格', color: 'gold' }],
        strategies: [{ type: 'value', text: '总分<2.5的小球选项可关注' }]
      },
      {
        title: '客队难翻盘',
        description: '首回合主场获胜的球队晋级概率超过80%',
        tags: [{ text: '首回合', color: 'purple' }, { text: '80%+晋级', color: 'gold' }],
        strategies: [{ type: 'warning', text: '首回合落后翻盘难度较大' }]
      },
    ]
  },
}

export default function HistoryAnalysis() {
  const [leagues, setLeagues] = useState<LeagueInfo[]>([])
  const [selLeague, setSelLeague] = useState<string | undefined>(undefined)
  const [filters, setFilters] = useState<Filters | null>(null)
  const [stats, setStats] = useState<StatsData | null>(null)
  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [totalMatches, setTotalMatches] = useState(0)
  const [oddsDist, setOddsDist] = useState<OddsDist[]>([])
  const [loading, setLoading] = useState(false)
  const [statsLoading, setStatsLoading] = useState(false)

  // 筛选条件
  const [selSeasons, setSelSeasons] = useState<number[]>([])
  const [selHandicap, setSelHandicap] = useState<number | undefined>(undefined)
  const [oddHomeMin, setOddHomeMin] = useState<number | null>(null)
  const [oddHomeMax, setOddHomeMax] = useState<number | null>(null)
  const [oddDrawMin, setOddDrawMin] = useState<number | null>(null)
  const [oddDrawMax, setOddDrawMax] = useState<number | null>(null)
  const [oddAwayMin, setOddAwayMin] = useState<number | null>(null)
  const [oddAwayMax, setOddAwayMax] = useState<number | null>(null)
  const [page, setPage] = useState(1)
  const [oddsType, setOddsType] = useState('home')
  const [analyzing, setAnalyzing] = useState(false)
  const [aiResult, setAiResult] = useState<any>(null)
  const [showAiModal, setShowAiModal] = useState(false)

  // 加载联赛列表
  useEffect(() => {
    api.get('/history/leagues').then(({ data }) => {
      const list = data.leagues || []
      setLeagues(list)
      if (list.length > 0 && !selLeague) {
        setSelLeague(list[0].id)
      }
    }).catch(() => {})
  }, [])  // eslint-disable-line

  // 加载筛选选项（联赛切换时重新加载）
  useEffect(() => {
    if (!selLeague) return
    api.get('/history/filters', { params: { league: selLeague } }).then(({ data }) => {
      setFilters(data)
    }).catch(() => {})
    // 联赛切换后重新加载数据
    loadStats()
    loadMatches(1)
  }, [selLeague])  // eslint-disable-line

  // 构建查询参数
  const buildParams = useCallback(() => {
    const params: Record<string, any> = {}
    if (selLeague) params.league = selLeague
    if (selSeasons.length > 0) params.seasons = selSeasons.join(',')
    if (selHandicap !== undefined) params.ah_handicap = selHandicap
    if (oddHomeMin !== null) params.odd_home_min = oddHomeMin
    if (oddHomeMax !== null) params.odd_home_max = oddHomeMax
    if (oddDrawMin !== null) params.odd_draw_min = oddDrawMin
    if (oddDrawMax !== null) params.odd_draw_max = oddDrawMax
    if (oddAwayMin !== null) params.odd_away_min = oddAwayMin
    if (oddAwayMax !== null) params.odd_away_max = oddAwayMax
    return params
  }, [selLeague, selSeasons, selHandicap, oddHomeMin, oddHomeMax, oddDrawMin, oddDrawMax, oddAwayMin, oddAwayMax])

  // 加载统计数据
  const loadStats = useCallback(async () => {
    setStatsLoading(true)
    try {
      const params = buildParams()
      const [statsRes, oddsRes] = await Promise.all([
        api.get('/history/stats', { params }),
        api.get('/history/odds-distribution', { params: { ...params, odds_type: oddsType, step: 0.5 } }),
      ])
      setStats(statsRes.data)
      setOddsDist(oddsRes.data.distribution || [])
    } catch { /* ignore */ }
    setStatsLoading(false)
  }, [buildParams, oddsType])

  // 加载比赛列表
  const loadMatches = useCallback(async (p: number = 1) => {
    setLoading(true)
    try {
      const params = { ...buildParams(), page: p, page_size: 20 }
      const { data } = await api.get('/history/matches', { params })
      setMatches(data.matches || [])
      setTotalMatches(data.total || 0)
      setPage(p)
    } catch { /* ignore */ }
    setLoading(false)
  }, [buildParams])

  // 初始加载
  useEffect(() => {
    if (selLeague) {
      loadStats()
      loadMatches(1)
    }
  }, [])  // eslint-disable-line

  // 赔率类型切换时重新加载
  useEffect(() => {
    if (selLeague) {
      loadStats()
    }
  }, [oddsType])  // eslint-disable-line

  // AI自动分析
  const handleAiAnalyze = async () => {
    setAnalyzing(true)
    try {
      const { data } = await api.post('/history/ai-analyze', null, { params: { league: selLeague } })
      setAiResult(data)
      setShowAiModal(true)
    } catch { message.error('分析失败') }
    setAnalyzing(false)
  }

  // 渲染AI分析结果
  const renderAiResult = () => {
    if (!aiResult?.findings) return null
    return (
      <div>
        <Alert message={`基于 ${aiResult.total_matches} 场历史比赛数据分析`} type="info" showIcon style={{ marginBottom: 16 }} />
        {aiResult.findings.map((finding: any, idx: number) => (
          <Card key={idx} size="small" title={<><span style={{ fontSize: 16 }}>{finding.icon}</span> {finding.category} <Tag>{finding.description}</Tag></>} style={{ marginBottom: 12 }}>
            {finding.items.map((item: any, i: number) => (
              <div key={i}>
                {/* 赔率偏差 */}
                {item.type && (
                  <div style={{ padding: '8px 0', borderBottom: '1px solid #f0f0f0' }}>
                    <Tag color="blue">{item.type}</Tag> 赔率区间 <b>{item.range}</b>
                    <Space style={{ marginLeft: 16 }}>
                      <span>比赛数: <b>{item.count}</b></span>
                      <span>实际胜率: <b style={{ color: item.deviation > 0 ? '#52c41a' : '#ff4d4f' }}>{item.actual_rate}%</b></span>
                      <span>隐含概率: <b>{item.implied_rate}%</b></span>
                      <span>偏差: <Tag color={item.deviation > 0 ? 'green' : 'red'}>{item.deviation > 0 ? '+' : ''}{item.deviation}%</Tag></span>
                    </Space>
                    <div style={{ marginTop: 4, color: '#666', fontSize: 12 }}>{item.interpretation}</div>
                  </div>
                )}
                {/* 亚盘规律 */}
                {item.handicap !== undefined && (
                  <div style={{ padding: '8px 0', borderBottom: '1px solid #f0f0f0' }}>
                    <Tag color="purple">盘口 {item.handicap}</Tag>
                    <Space style={{ marginLeft: 16 }}>
                      <span>样本: <b>{item.total}场</b></span>
                      <span>上盘率: <b style={{ color: item.deviation > 0 ? '#52c41a' : '#ff4d4f' }}>{item.upper_rate}%</b></span>
                      <span>偏差: <Tag color={item.deviation > 0 ? 'green' : 'red'}>{item.deviation > 0 ? '+' : ''}{item.deviation}%</Tag></span>
                    </Space>
                    <div style={{ marginTop: 4, color: '#666', fontSize: 12 }}>{item.interpretation}</div>
                  </div>
                )}
                {/* 进球规律 */}
                {item.avg_goals !== undefined && (
                  <Row gutter={16}>
                    <Col span={8}>
                      <Statistic title="场均进球" value={item.avg_goals} precision={2} />
                    </Col>
                    <Col span={8}>
                      <Statistic title="大球率" value={item.over_rate} suffix="%" valueStyle={{ color: '#52c41a' }} />
                    </Col>
                    <Col span={8}>
                      <Statistic title="总样本" value={aiResult.total_matches} />
                    </Col>
                  </Row>
                )}
                {item.top_goals && (
                  <div style={{ marginTop: 8 }}>
                    <b>常见进球分布:</b>
                    <Space>
                      {item.top_goals.map((g: any) => (
                        <Tag key={g.goals} color="cyan">{g.goals}球 {g.rate}%</Tag>
                      ))}
                    </Space>
                  </div>
                )}
                {/* 冷门分析 */}
                {item.upset_rate !== undefined && (
                  <Row gutter={16}>
                    <Col span={12}>
                      <Statistic title="低赔方输球率" value={item.upset_rate} suffix="%" valueStyle={{ color: '#ff4d4f' }} />
                    </Col>
                    <Col span={12}>
                      <Statistic title="冷门场次" value={item.upset_count} />
                    </Col>
                  </Row>
                )}
                {item.recent_upsets && item.recent_upsets.length > 0 && (
                  <div style={{ marginTop: 8 }}>
                    <b>冷门示例:</b>
                    <div style={{ fontSize: 12, color: '#666' }}>
                      {item.recent_upsets.map((u: any, idx: number) => (
                        <div key={idx}>{u.home_team} {u.score} {u.away_team} (赔率{u.odds})</div>
                      ))}
                    </div>
                  </div>
                )}
                {/* 主场优势 */}
                {item.home_win_rate !== undefined && (
                  <div>
                    <Progress percent={item.home_win_rate} strokeColor="#f5222d" format={p => `主胜 ${p}%`} />
                    <Progress percent={item.draw_rate} strokeColor="#faad14" format={p => `平局 ${p}%`} />
                    <Progress percent={item.away_win_rate} strokeColor="#1890ff" format={p => `客胜 ${p}%`} />
                    <div style={{ marginTop: 8, textAlign: 'center' }}>
                      <Tag color={item.home_advantage > 0 ? 'green' : 'red'}>
                        主场优势: {item.home_advantage > 0 ? '+' : ''}{item.home_advantage}%
                      </Tag>
                    </div>
                  </div>
                )}
                {/* 综合建议 */}
                {item.suggestions && (
                  <div>
                    {item.suggestions.map((s: string, idx: number) => (
                      <div key={idx} style={{ padding: '4px 0', color: '#333' }}>
                        <Tag color="gold">建议{idx + 1}</Tag> {s}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </Card>
        ))}
      </div>
    )
  }

  // 执行筛选
  const handleSearch = () => {
    loadStats()
    loadMatches(1)
  }

  // 重置筛选
  const handleReset = () => {
    setSelSeasons([])
    setSelHandicap(undefined)
    setOddHomeMin(null)
    setOddHomeMax(null)
    setOddDrawMin(null)
    setOddDrawMax(null)
    setOddAwayMin(null)
    setOddAwayMax(null)
    setOddsType('home')
    setTimeout(() => { loadStats(); loadMatches(1) }, 0)
  }

  const resultTag = (home: number, away: number) => {
    if (home > away) return <Tag color="red">主胜</Tag>
    if (home < away) return <Tag color="blue">客胜</Tag>
    return <Tag color="orange">平局</Tag>
  }

  // 比赛列表列定义
  const columns = [
    { title: '赛季', dataIndex: 'season', width: 70 },
    { title: '日期', dataIndex: 'match_date', width: 100 },
    { title: '主队', dataIndex: 'home_team', width: 120 },
    { title: '比分', key: 'score', width: 70, render: (_: any, r: MatchRecord) => (
      <span style={{ fontWeight: 600 }}>{r.score_home}:{r.score_away}</span>
    )},
    { title: '客队', dataIndex: 'away_team', width: 120 },
    { title: '结果', key: 'result', width: 70, render: (_: any, r: MatchRecord) => resultTag(r.score_home, r.score_away) },
    { title: '欧赔(主/平/客)', key: 'odds', width: 150, render: (_: any, r: MatchRecord) => (
      <span style={{ fontSize: 11 }}>
        <span style={{ color: '#f5222d' }}>{r.odd_home?.toFixed(2)}</span>
        {' / '}
        <span style={{ color: '#faad14' }}>{r.odd_draw?.toFixed(2)}</span>
        {' / '}
        <span style={{ color: '#1890ff' }}>{r.odd_away?.toFixed(2)}</span>
      </span>
    )},
    { title: '亚盘', key: 'ah', width: 150, render: (_: any, r: MatchRecord) => {
      if (r.ah_handicap === null) return <span style={{ color: '#ccc' }}>-</span>
      // 根据ah_handicap类型显示不同格式
      const displayText = typeof r.ah_handicap === 'number' 
        ? r.ah_handicap.toFixed(2)
        : r.ah_handicap;
      const isString = typeof r.ah_handicap === 'string';
      return (
        <span style={{ fontSize: 11 }}>
          <Tag color={isString ? 'blue' : 'purple'} style={{ fontSize: 10 }}>{displayText}</Tag>
          {r.ah_home_odds?.toFixed(2)}/{r.ah_away_odds?.toFixed(2)}
        </span>
      )
    }},
    { title: '大小球', key: 'ou', width: 100, render: (_: any, r: MatchRecord) => {
      if (!r.p_over_25) return <span style={{ color: '#ccc' }}>-</span>
      const total = r.score_home + r.score_away
      return (
        <Tooltip title={`大2.5: ${r.p_over_25} / 小2.5: ${r.p_under_25}`}>
          <Tag color={total > 2 ? 'green' : 'orange'}>{total > 2 ? '大' : '小'} ({total}球)</Tag>
        </Tooltip>
      )
    }},
    { title: '半场', key: 'ht', width: 70, render: (_: any, r: MatchRecord) => {
      const htMap: Record<string, string> = { 'H': '主胜', 'D': '平', 'A': '客胜' }
      return <span style={{ fontSize: 11, color: '#666' }}>{r.ht_result ? htMap[r.ht_result] || r.ht_result : '-'}</span>
    }},
  ]

  // 赔率分布列
  const oddsColumns = [
    { title: '赔率区间', dataIndex: 'range', width: 100 },
    { title: '比赛数', dataIndex: 'count', width: 70 },
    { title: '实际胜率', key: 'actual', width: 100, render: (_: any, r: OddsDist) => (
      <span style={{ fontWeight: 600, color: r.actual_rate >= 50 ? '#52c41a' : '#333' }}>{r.actual_rate}%</span>
    )},
    { title: '隐含概率', key: 'implied', width: 90, render: (_: any, r: OddsDist) => (
      <span style={{ color: '#888' }}>{r.implied_rate}%</span>
    )},
    { title: '偏差', key: 'dev', width: 90, render: (_: any, r: OddsDist) => (
      <span style={{ color: r.deviation > 0 ? '#52c41a' : '#ff4d4f', fontWeight: 500 }}>
        {r.deviation > 0 ? '+' : ''}{r.deviation}%
      </span>
    )},
    { title: '分布', key: 'bar', render: (_: any, r: OddsDist) => (
      <Progress percent={r.actual_rate} size="small" strokeColor={r.deviation > 0 ? '#52c41a' : '#1890ff'} />
    )},
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <BarChartOutlined style={{ marginRight: 8 }} />
          历史规律分析
          <span style={{ fontSize: 13, color: '#888', marginLeft: 12 }}>
            共 {filters?.total_matches || 0} 场历史比赛
          </span>
        </h2>
        <Space>
          <Button icon={<RobotOutlined />} onClick={handleAiAnalyze} loading={analyzing}>
            AI分析
          </Button>
          <Select
            value={selLeague}
            onChange={(v) => { setSelLeague(v); setSelSeasons([]); setSelHandicap(undefined) }}
            style={{ width: 200 }}
            options={leagues.map(lg => ({ label: `${lg.name} (${lg.total_matches}场 ${lg.seasons})`, value: lg.id }))}
          />
        </Space>
      </div>

      {/* 筛选面板 */}
      <Card size="small" style={{ marginBottom: 16 }}>
        <Row gutter={[16, 12]} align="middle">
          <Col>
            <span style={{ color: '#666', marginRight: 8 }}><FilterOutlined /> 赛季:</span>
            <Select
              mode="multiple"
              placeholder="全部赛季"
              style={{ width: 200 }}
              value={selSeasons}
              onChange={setSelSeasons}
              options={filters?.seasons.map(s => ({ label: `${s}`, value: s }))}
              maxTagCount={3}
              allowClear
            />
          </Col>
          <Col>
            <span style={{ color: '#666', marginRight: 8 }}>亚盘:</span>
            <Select
              placeholder="全部盘口"
              style={{ width: 120 }}
              value={selHandicap}
              onChange={setSelHandicap}
              allowClear
              options={filters?.handicaps.map(h => ({ label: `${h}`, value: h }))}
            />
          </Col>
          <Col>
            <span style={{ color: '#666', marginRight: 4 }}>主胜赔率:</span>
            <InputNumber size="small" placeholder="最小" style={{ width: 70 }} value={oddHomeMin} onChange={v => setOddHomeMin(v)} step={0.1} min={1} />
            <span style={{ margin: '0 4px' }}>-</span>
            <InputNumber size="small" placeholder="最大" style={{ width: 70 }} value={oddHomeMax} onChange={v => setOddHomeMax(v)} step={0.1} min={1} />
          </Col>
          <Col>
            <span style={{ color: '#666', marginRight: 4 }}>平局赔率:</span>
            <InputNumber size="small" placeholder="最小" style={{ width: 70 }} value={oddDrawMin} onChange={v => setOddDrawMin(v)} step={0.1} min={1} />
            <span style={{ margin: '0 4px' }}>-</span>
            <InputNumber size="small" placeholder="最大" style={{ width: 70 }} value={oddDrawMax} onChange={v => setOddDrawMax(v)} step={0.1} min={1} />
          </Col>
          <Col>
            <span style={{ color: '#666', marginRight: 4 }}>客胜赔率:</span>
            <InputNumber size="small" placeholder="最小" style={{ width: 70 }} value={oddAwayMin} onChange={v => setOddAwayMin(v)} step={0.1} min={1} />
            <span style={{ margin: '0 4px' }}>-</span>
            <InputNumber size="small" placeholder="最大" style={{ width: 70 }} value={oddAwayMax} onChange={v => setOddAwayMax(v)} step={0.1} min={1} />
          </Col>
          <Col>
            <Space>
              <Button type="primary" icon={<AimOutlined />} onClick={handleSearch}>筛选</Button>
              <Button icon={<ReloadOutlined />} onClick={handleReset}>重置</Button>
            </Space>
          </Col>
        </Row>
      </Card>

      {/* 联赛特点 */}
      {LEAGUE_FEATURES[selLeague || ''] && (
        <Card
          size="small"
          style={{ marginBottom: 16, background: LEAGUE_FEATURES[selLeague || ''].color }}
          title={
            <span>
              {LEAGUE_FEATURES[selLeague || ''].icon}
              <span style={{ marginLeft: 8 }}>本联赛特点</span>
            </span>
          }
        >
          <Row gutter={[16, 12]}>
            {LEAGUE_FEATURES[selLeague || ''].features.map((feature, idx) => (
              <Col span={12} key={idx}>
                <Card
                  size="small"
                  style={{ marginBottom: 0 }}
                  title={
                    <span style={{ fontSize: 13 }}>
                      <AlertOutlined style={{ marginRight: 6, color: '#1890ff' }} />
                      {feature.title}
                    </span>
                  }
                >
                  <div style={{ fontSize: 12, color: '#666', marginBottom: 8 }}>{feature.description}</div>
                  <Space wrap size={[4, 4]}>
                    {feature.tags.map((tag, i) => (
                      <Tag key={i} color={tag.color}>{tag.text}</Tag>
                    ))}
                  </Space>
                  <Divider style={{ margin: '8px 0' }} />
                  {feature.strategies.map((strategy, i) => (
                    <Tag
                      key={i}
                      icon={strategy.type === 'value' ? <ThunderboltOutlined /> : <AlertOutlined />}
                      color={strategy.type === 'value' ? 'cyan' : 'orange'}
                      style={{ marginBottom: 4 }}
                    >
                      {strategy.text}
                    </Tag>
                  ))}
                </Card>
              </Col>
            ))}
          </Row>
        </Card>
      )}

      {/* 统计区域 */}
      <Spin spinning={statsLoading}>
        {stats && stats.total > 0 ? (
          <>
            <Row gutter={16} style={{ marginBottom: 16 }}>
              {/* 方向胜率 */}
              <Col span={8}>
                <Card size="small" title={<><TrophyOutlined /> 方向胜率 <Tag>{stats.total}场</Tag></>}>
                  <div style={{ marginBottom: 8 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <span>主胜</span><span style={{ fontWeight: 600, color: '#f5222d' }}>{stats.direction.home_win.rate}% ({stats.direction.home_win.count})</span>
                    </div>
                    <Progress percent={stats.direction.home_win.rate} strokeColor="#f5222d" size="small" showInfo={false} />
                  </div>
                  <div style={{ marginBottom: 8 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <span>平局</span><span style={{ fontWeight: 600, color: '#faad14' }}>{stats.direction.draw.rate}% ({stats.direction.draw.count})</span>
                    </div>
                    <Progress percent={stats.direction.draw.rate} strokeColor="#faad14" size="small" showInfo={false} />
                  </div>
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <span>客胜</span><span style={{ fontWeight: 600, color: '#1890ff' }}>{stats.direction.away_win.rate}% ({stats.direction.away_win.count})</span>
                    </div>
                    <Progress percent={stats.direction.away_win.rate} strokeColor="#1890ff" size="small" showInfo={false} />
                  </div>
                </Card>
              </Col>

              {/* 大小球 */}
              <Col span={8}>
                <Card size="small" title={<><ThunderboltOutlined /> 大小球 (2.5)</>}>
                  <Row gutter={16}>
                    <Col span={12}>
                      <Statistic title="大球" value={stats.over_under.over_25.rate} suffix="%" precision={1}
                        valueStyle={{ color: '#52c41a', fontSize: 22 }} />
                      <div style={{ fontSize: 12, color: '#888' }}>{stats.over_under.over_25.count}场</div>
                    </Col>
                    <Col span={12}>
                      <Statistic title="小球" value={stats.over_under.under_25.rate} suffix="%" precision={1}
                        valueStyle={{ color: '#fa8c16', fontSize: 22 }} />
                      <div style={{ fontSize: 12, color: '#888' }}>{stats.over_under.under_25.count}场</div>
                    </Col>
                  </Row>
                  <Divider style={{ margin: '12px 0' }} />
                  <div style={{ textAlign: 'center' }}>
                    <Statistic title="场均进球" value={stats.over_under.avg_goals} precision={2}
                      valueStyle={{ fontSize: 18 }} />
                  </div>
                </Card>
              </Col>

              {/* 半场统计 */}
              <Col span={8}>
                <Card size="small" title="半场结果分布">
                  <div style={{ marginBottom: 8 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <span>半场主胜</span><span style={{ color: '#f5222d' }}>{stats.halftime.home.rate}%</span>
                    </div>
                    <Progress percent={stats.halftime.home.rate} strokeColor="#f5222d" size="small" showInfo={false} />
                  </div>
                  <div style={{ marginBottom: 8 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <span>半场平局</span><span style={{ color: '#faad14' }}>{stats.halftime.draw.rate}%</span>
                    </div>
                    <Progress percent={stats.halftime.draw.rate} strokeColor="#faad14" size="small" showInfo={false} />
                  </div>
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                      <span>半场客胜</span><span style={{ color: '#1890ff' }}>{stats.halftime.away.rate}%</span>
                    </div>
                    <Progress percent={stats.halftime.away.rate} strokeColor="#1890ff" size="small" showInfo={false} />
                  </div>
                </Card>
              </Col>
            </Row>

            {/* 亚盘统计 */}
            {stats.asian_handicap.length > 0 && (
              <Card size="small" title={
                                <span>
                                  亚盘盘口规律
                                  <span style={{ fontSize: 11, color: '#888', marginLeft: 12, fontWeight: 400 }}>
                                    <span style={{ color: '#52c41a' }}>+X</span>主让 | <span style={{ color: '#ff4d4f' }}>-X</span>主受让
                                  </span>
                                </span>
                              } style={{ marginBottom: 16 }}>
                <Table
                  dataSource={stats.asian_handicap}
                  rowKey="handicap"
                  size="small"
                  pagination={false}
                  columns={[
                    { title: '盘口', dataIndex: 'handicap', width: 80, render: (v: number) => <Tag color="purple">{v}</Tag> },
                    { title: '比赛数', dataIndex: 'total', width: 80 },
                    { title: '上盘(主让)', key: 'upper', width: 120, render: (_: any, r: any) => (
                      <span style={{ color: '#52c41a', fontWeight: 500 }}>{r.upper_rate}% ({r.upper})</span>
                    )},
                    { title: '下盘', key: 'lower', width: 120, render: (_: any, r: any) => (
                      <span style={{ color: '#ff4d4f' }}>{r.lower_rate}% ({r.lower})</span>
                    )},
                    { title: '走盘', key: 'push', width: 100, render: (_: any, r: any) => (
                      <span style={{ color: '#888' }}>{r.push_rate}% ({r.push})</span>
                    )},
                    { title: '上盘命中率', key: 'bar', render: (_: any, r: any) => (
                      <Progress percent={r.upper_rate} size="small"
                        strokeColor={r.upper_rate >= 50 ? '#52c41a' : '#ff4d4f'} />
                    )},
                  ]}
                />
              </Card>
            )}

            {/* 赔率区间分析 */}
            <Card size="small" title="赔率区间胜率分析" style={{ marginBottom: 16 }}
              extra={
                <Select value={oddsType} onChange={(v) => { setOddsType(v); }} style={{ width: 100 }} size="small"
                  options={[
                    { label: '主胜赔率', value: 'home' },
                    { label: '平局赔率', value: 'draw' },
                    { label: '客胜赔率', value: 'away' },
                  ]}
                />
              }
            >
              {oddsDist.length > 0 ? (
                <Table dataSource={oddsDist} rowKey="range" size="small" pagination={false} columns={oddsColumns} />
              ) : <Empty description="暂无数据" />}
            </Card>
          </>
        ) : (
          !statsLoading && <Card style={{ marginBottom: 16 }}><Empty description="没有符合条件的比赛，请调整筛选条件" /></Card>
        )}
      </Spin>

      {/* 比赛列表 */}
      <Card size="small" title={`比赛列表 (${totalMatches}场)`}>
        <Table
          dataSource={matches}
          columns={columns}
          rowKey="id"
          size="small"
          loading={loading}
          pagination={{
            current: page,
            total: totalMatches,
            pageSize: 20,
            showTotal: (t) => `共 ${t} 场`,
            onChange: (p) => loadMatches(p),
          }}
        />
      </Card>

      {/* AI分析结果弹窗 */}
      <Modal
        title={<><RobotOutlined style={{ marginRight: 8 }} />AI规律分析报告</>}
        open={showAiModal}
        onCancel={() => setShowAiModal(false)}
        footer={null}
        width={800}
      >
        {aiResult && aiResult.total_matches && renderAiResult()}
      </Modal>
    </div>
  )
}
