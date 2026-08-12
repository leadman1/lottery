import { useState, useEffect, useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Button, Table, Tag, Space, Slider, Switch,
  Select, Statistic, message, Tooltip, Badge, Divider, Popconfirm, InputNumber,
} from 'antd'
import {
  ThunderboltOutlined, ReloadOutlined, SettingOutlined,
  WarningOutlined, TrophyOutlined, CheckOutlined,
  FilterOutlined, LinkOutlined, BarChartOutlined,
} from '@ant-design/icons'
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

interface MatchCandidate {
  match_id: string
  league: string
  league_name: string
  home_team: string
  away_team: string
  match_time: string
  prediction: string
  confidence: number
  prob_diff: number
  odds: number
  value_bet: string | null
  cold_surprise: string | null
  trap_alert: string | null
}

interface ParlayCombo {
  combo_id: string
  matches: MatchCandidate[]
  total_odds: number
  confidence: number
  combo_type: string
}

interface ParlayResult {
  config: ParlayConfig
  candidates_count: number
  combos_count: number
  candidates: MatchCandidate[]
  combos: ParlayCombo[]
}

interface ParlayConfig {
  min_confidence: number
  min_prob_diff: number
  min_value_deviation: number
  min_cold_surprise_rate: number
  leagues: string[]
  exclude_leagues: string[]
  odds_min: number
  odds_max: number
  min_parlay_count: number
  max_parlay_count: number
  prefer_value_bets: boolean
  prefer_cold_surprises: boolean
  exclude_same_league: boolean
  exclude_same_time: boolean
  sort_by: string
}

const LEAGUE_OPTIONS = [
  { value: '', label: '全部联赛' },
  { value: 'K1', label: 'K联赛' },
  { value: 'K2', label: 'K2联赛' },
  { value: 'NOR', label: '挪超' },
  { value: 'SWE', label: '瑞典超' },
]

export default function ParlayGenerator() {
  const [config, setConfig] = useState<ParlayConfig>({
    min_confidence: 0.35,
    min_prob_diff: 0.0,  // 设为0以包含高置信度比赛
    min_value_deviation: 0.02,
    min_cold_surprise_rate: 0.15,
    leagues: [],
    exclude_leagues: [],
    odds_min: 1.20,
    odds_max: 15.0,
    min_parlay_count: 2,
    max_parlay_count: 5,
    prefer_value_bets: true,
    prefer_cold_surprises: false,
    exclude_same_league: false,
    exclude_same_time: true,
    sort_by: 'confidence',
  })
  
  const [presets, setPresets] = useState<{ name: string; description: string; config: Partial<ParlayConfig> }[]>([])
  const [result, setResult] = useState<ParlayResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [predictions, setPredictions] = useState<any[]>([])
  const [_, setConfirmedCombos] = useState<Set<string>>(new Set())
  const [stakeAmount, setStakeAmount] = useState<number>(10)
  const autoGenerateRef = useRef(false)
  const navigate = useNavigate()

  // 加载预设
  useEffect(() => {
    api.get('/parlay/presets').then(({ data }) => {
      setPresets(data.presets)
    })
  }, [])

  // 获取当日预测
  const fetchPredictions = useCallback(async () => {
    try {
      const { data } = await api.post('/predictions/predict-all')
      setPredictions(data.predictions || [])
    } catch {
      message.error('获取预测数据失败')
    }
  }, [])

  // 获取预测后自动生成组单
  useEffect(() => {
    fetchPredictions()
  }, [])

  // 首次加载时自动生成组单
  useEffect(() => {
    if (predictions.length > 0 && !autoGenerateRef.current) {
      autoGenerateRef.current = true
      handleGenerate()
    }
  }, [predictions.length])

  // 生成组单
  const handleGenerate = async () => {
    if (predictions.length === 0) {
      return
    }
    
    setLoading(true)
    try {
      const { data } = await api.post('/parlay/generate', {
        config,
        predictions,
      })
      setResult(data)
      // 用户手动生成时显示提示
      if (data.combos_count > 0) {
        message.success(`生成了 ${data.combos_count} 个2串1组合`)
      } else {
        message.info('没有符合条件的组合，请调整参数')
      }
    } catch {
      message.error('生成组单失败')
    } finally {
      setLoading(false)
    }
  }

  // 确认投注组合
  const handleConfirmCombo = async (combo: ParlayCombo) => {
    try {
      await api.post('/parlay-records', {
        combo_id: combo.combo_id,
        combo_type: combo.combo_type,
        total_odds: combo.total_odds,
        confidence: combo.confidence,
        matches: combo.matches,
        stake: stakeAmount,
      })
      setConfirmedCombos(prev => new Set([...prev, combo.combo_id]))
      message.success(`已确认投注 ${stakeAmount}元`)
    } catch (err: any) {
      message.error(err.response?.data?.detail || '确认失败')
    }
  }

  // 应用预设 - 合并预设配置和当前配置
  const applyPreset = (presetConfig: Partial<ParlayConfig>) => {
    setConfig(prev => ({
      ...prev,
      ...presetConfig,
    }))
    message.success('已应用预设配置')
  }

  const candidateColumns = [
    {
      title: '联赛',
      dataIndex: 'league',
      width: 80,
      render: (v: string) => <Tag color="blue">{v}</Tag>,
    },
    {
      title: '比赛',
      key: 'match',
      render: (_: unknown, r: MatchCandidate) => (
        <Space direction="vertical" size={0}>
          <span><b>{r.home_team}</b> vs <b>{r.away_team}</b></span>
          <span style={{ fontSize: 11, color: '#999' }}>{r.match_time}</span>
        </Space>
      ),
    },
    {
      title: '推荐',
      dataIndex: 'prediction',
      width: 70,
      render: (v: string) => <Tag color="green">{v}</Tag>,
    },
    {
      title: '赔率',
      dataIndex: 'odds',
      width: 70,
      render: (v: number) => <b style={{ color: '#1890ff' }}>{v.toFixed(2)}</b>,
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      width: 100,
      render: (v: number) => (
        <Tag color={v > 0.6 ? 'green' : v > 0.45 ? 'orange' : 'red'}>
          {(v * 100).toFixed(0)}%
        </Tag>
      ),
    },
    {
      title: '价值',
      dataIndex: 'value_bet',
      width: 80,
      render: (v: string | null) => v ? (
        <Tooltip title={v}><Badge status="processing" text={<span style={{ fontSize: 11, color: '#52c41a' }}>价值</span>} /></Tooltip>
      ) : <span style={{ color: '#ccc' }}>-</span>,
    },
    {
      title: '冷门',
      dataIndex: 'cold_surprise',
      width: 70,
      render: (v: string | null) => v ? (
        <Tooltip title={v}><Badge status="warning" text={<span style={{ fontSize: 11, color: '#fa8c16' }}>冷门</span>} /></Tooltip>
      ) : <span style={{ color: '#ccc' }}>-</span>,
    },
  ]

  const comboColumns = [
    {
      title: '组合',
      key: 'combo',
      render: (_: unknown, r: ParlayCombo) => (
        <Space direction="vertical" size={4}>
          {r.matches.map((m) => (
            <div key={m.match_id} style={{ fontSize: 12 }}>
              <Tag color="blue" style={{ marginRight: 4 }}>{m.league}</Tag>
              <b>{m.home_team}</b> vs <b>{m.away_team}</b>
              <Tag color="green" style={{ marginLeft: 4 }}>{m.prediction}</Tag>
              <span style={{ color: '#1890ff', marginLeft: 4 }}>@{m.odds.toFixed(2)}</span>
            </div>
          ))}
        </Space>
      ),
    },
    {
      title: '总赔率',
      dataIndex: 'total_odds',
      width: 100,
      render: (v: number) => <b style={{ color: '#722ed1', fontSize: 16 }}>{v.toFixed(2)}</b>,
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      width: 80,
      render: (v: number) => (
        <Tag color={v > 0.6 ? 'green' : v > 0.45 ? 'orange' : 'red'}>
          {(v * 100).toFixed(0)}%
        </Tag>
      ),
    },
    {
      title: '类型',
      dataIndex: 'combo_type',
      width: 100,
      render: (v: string) => {
        const typeMap: Record<string, { color: string; label: string }> = {
          value_bet: { color: 'processing', label: '价值投注' },
          cold_surprise: { color: 'warning', label: '冷门组合' },
          mixed: { color: 'gold', label: '混合型' },
          normal: { color: 'default', label: '普通' },
        }
        const t = typeMap[v] || typeMap.normal
        return <Badge status={t.color as any} text={t.label} />
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 100,
      render: (_: unknown, r: ParlayCombo) => (
        <Popconfirm
          title="确认投注此组合?"
          description={`总赔率: ${r.total_odds.toFixed(2)}, 置信度: ${(r.confidence * 100).toFixed(0)}%`}
          onConfirm={() => handleConfirmCombo(r)}
          okText="确认"
          cancelText="取消"
        >
          <Button type="primary" size="small" icon={<CheckOutlined />}>
            确认投注
          </Button>
        </Popconfirm>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <LinkOutlined style={{ marginRight: 8 }} />
          自动组单生成器
        </h2>
        <Space>
          <Button icon={<BarChartOutlined />} onClick={() => navigate('/parlay-stats')}>
            命中率追踪
          </Button>
          <Button icon={<ReloadOutlined />} onClick={fetchPredictions}>
            刷新预测
          </Button>
          <Button type="primary" icon={<ThunderboltOutlined />} onClick={handleGenerate} loading={loading}>
            生成2串1
          </Button>
        </Space>
      </div>

      <Row gutter={16}>
        {/* 左侧：参数配置 */}
        <Col span={8}>
          <Card 
            title={<><SettingOutlined /> 参数配置</>}
            extra={<Button type="link" size="small" onClick={() => setConfig({
              min_confidence: 0.50, min_prob_diff: 0.08, min_value_deviation: 0.03,
              min_cold_surprise_rate: 0.20, leagues: [], exclude_leagues: [],
              odds_min: 1.30, odds_max: 15.0, min_parlay_count: 2, max_parlay_count: 5,
              prefer_value_bets: true, prefer_cold_surprises: false,
              exclude_same_league: true, exclude_same_time: true, sort_by: 'confidence',
            })}>重置</Button>}
          >
            {/* 预设 */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ fontWeight: 600, marginBottom: 8, display: 'block' }}>快速预设</label>
              <Space wrap>
                {presets.map((p) => (
                  <Button key={p.name} size="small" onClick={() => applyPreset(p.config)}>
                    {p.name}
                  </Button>
                ))}
              </Space>
            </div>

            <Divider style={{ margin: '12px 0' }}>筛选条件</Divider>

            {/* 置信度 */}
            <div style={{ marginBottom: 16 }}>
              <label>最低置信度: {config.min_confidence.toFixed(2)}</label>
              <Slider
                min={0.30} max={0.80} step={0.01}
                value={config.min_confidence}
                onChange={(v) => setConfig({ ...config, min_confidence: v })}
                marks={{ 0.30: '30%', 0.50: '50%', 0.60: '60%', 0.80: '80%' }}
              />
            </div>

            {/* 概率差 - 设为0则包含所有比赛 */}
            <div style={{ marginBottom: 16 }}>
              <label>最小概率差: {config.min_prob_diff.toFixed(2)}</label>
              <Slider
                min={0} max={0.20} step={0.01}
                value={config.min_prob_diff}
                onChange={(v) => setConfig({ ...config, min_prob_diff: v })}
                marks={{ 0: '0%', 0.05: '5%', 0.10: '10%', 0.15: '15%', 0.20: '20%' }}
              />
            </div>

            {/* 赔率范围 */}
            <div style={{ marginBottom: 16 }}>
              <label>赔率范围: {config.odds_min.toFixed(2)} - {config.odds_max.toFixed(2)}</label>
              <Slider
                range
                min={1.10} max={20.0} step={0.10}
                value={[config.odds_min, config.odds_max]}
                onChange={([min, max]) => setConfig({ ...config, odds_min: min, odds_max: max })}
              />
            </div>

            {/* 价值投注偏差 */}
            <div style={{ marginBottom: 16 }}>
              <label>价值投注最小偏差: {config.min_value_deviation.toFixed(2)}</label>
              <Slider
                min={0.01} max={0.10} step={0.005}
                value={config.min_value_deviation}
                onChange={(v) => setConfig({ ...config, min_value_deviation: v })}
                marks={{ 0.01: '1%', 0.03: '3%', 0.05: '5%', 0.10: '10%' }}
              />
            </div>

            <Divider style={{ margin: '12px 0' }}>过滤条件</Divider>

            {/* 联赛过滤 */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', marginBottom: 4 }}>选择联赛</label>
              <Select
                mode="multiple"
                style={{ width: '100%' }}
                placeholder="全部联赛"
                options={LEAGUE_OPTIONS}
                value={config.leagues}
                onChange={(v) => setConfig({ ...config, leagues: v })}
              />
            </div>

            <Divider style={{ margin: '12px 0' }}>组单设置</Divider>

            {/* 最大组合数 */}
            <div style={{ marginBottom: 16 }}>
              <label>最大组合数: {config.max_parlay_count}</label>
              <Slider
                min={1} max={10} step={1}
                value={config.max_parlay_count}
                onChange={(v) => setConfig({ ...config, max_parlay_count: v })}
                marks={{ 1: '1', 3: '3', 5: '5', 10: '10' }}
              />
            </div>

            {/* 每单投注金额 */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', marginBottom: 4 }}>每单投注金额 (元)</label>
              <InputNumber
                min={1} max={10000} step={1}
                value={stakeAmount}
                onChange={(v) => setStakeAmount(v || 10)}
                style={{ width: '100%' }}
                formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
                parser={value => value!.replace(/¥\s?|(,*)/g, '') as any}
              />
            </div>

            {/* 开关选项 */}
            <Space direction="vertical" style={{ width: '100%' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>优先选择价值投注</span>
                <Switch checked={config.prefer_value_bets} onChange={(v) => setConfig({ ...config, prefer_value_bets: v })} />
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>优先选择冷门发现</span>
                <Switch checked={config.prefer_cold_surprises} onChange={(v) => setConfig({ ...config, prefer_cold_surprises: v })} />
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>排除同联赛组合</span>
                <Switch checked={config.exclude_same_league} onChange={(v) => setConfig({ ...config, exclude_same_league: v })} />
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>排除同时开赛</span>
                <Switch checked={config.exclude_same_time} onChange={(v) => setConfig({ ...config, exclude_same_time: v })} />
              </div>
            </Space>
          </Card>
        </Col>

        {/* 右侧：结果展示 */}
        <Col span={16}>
          {/* 统计卡片 */}
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={6}>
              <Card size="small">
                <Statistic title="候选比赛" value={result?.candidates_count || 0} prefix={<FilterOutlined />} valueStyle={{ color: '#1890ff' }} />
              </Card>
            </Col>
            <Col span={6}>
              <Card size="small">
                <Statistic title="生成组合" value={result?.combos_count || 0} prefix={<TrophyOutlined />} valueStyle={{ color: '#52c41a' }} />
              </Card>
            </Col>
            <Col span={6}>
              <Card size="small">
                <Statistic 
                  title="平均总赔率" 
                  value={result?.combos.length ? (result.combos.reduce((s, c) => s + c.total_odds, 0) / result.combos.length).toFixed(2) : '0'} 
                  suffix="x" 
                  valueStyle={{ color: '#722ed1' }} 
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card size="small">
                <Statistic 
                  title="平均置信度" 
                  value={result?.combos.length ? (result.combos.reduce((s, c) => s + c.confidence, 0) / result.combos.length * 100).toFixed(0) : '0'} 
                  suffix="%" 
                  valueStyle={{ color: '#faad14' }} 
                />
              </Card>
            </Col>
          </Row>

          {/* 候选比赛 */}
          <Card 
            title={<><FilterOutlined /> 候选比赛 ({result?.candidates_count || 0})</>}
            style={{ marginBottom: 16 }}
            extra={<span style={{ fontSize: 12, color: '#999' }}>从当日预测中筛选符合条件的比赛</span>}
          >
            <Table
              rowKey="match_id"
              columns={candidateColumns}
              dataSource={result?.candidates || []}
              pagination={{ pageSize: 5, size: 'small' }}
              size="small"
              scroll={{ x: 700 }}
            />
          </Card>

          {/* 生成的组合 */}
          <Card 
            title={<><LinkOutlined /> 2串1组合 ({result?.combos_count || 0})</>}
            style={{ marginBottom: 16 }}
          >
            {result?.combos.length ? (
              <Table
                rowKey="combo_id"
                columns={comboColumns}
                dataSource={result.combos}
                pagination={false}
                size="small"
                scroll={{ x: 700 }}
              />
            ) : (
              <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
                <WarningOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                <div>暂无组合，请调整参数后重新生成</div>
              </div>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}
