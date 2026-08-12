import { useState, useEffect, useMemo, ReactNode } from 'react'
import { Card, Form, Input, Select, InputNumber, Button, Table, Statistic, Row, Col, message, Tag, Space, Checkbox, Radio, Descriptions, Empty } from 'antd'
import { PlayCircleOutlined, ReloadOutlined, TrophyOutlined, ThunderboltOutlined, ClearOutlined } from '@ant-design/icons'
import axios from 'axios'

const API_BASE = '/api'

interface Strategy {
  name: string
  display_name: string
  description: string
  params: Record<string, any>
}

interface BacktestConfig {
  predictor: string  // real_engine=真实引擎（与预测分析一致），v3_fusion=简化版
  strategy: string
  league: string
  start_date: string
  end_date: string
  weight_elo: number
  weight_market: number
  weight_poisson: number
  confidence_threshold: number
  enable_confidence_filter: boolean
  min_ev: number
  enable_value_filter: boolean
  odds_min: number
  odds_max: number
  enable_odds_filter: boolean
  min_cold_score: number
  require_strong_cold: boolean
  stake_amount: number
}

interface TradeDetail {
  index: number
  match_id: number
  date: string
  home_team: string
  away_team: string
  score: string
  actual_result: string
  strategy: string
  strategy_reason: string
  direction: string
  odds: number
  stake: number
  prob_home: number
  prob_draw: number
  prob_away: number
  recommended: string
  confidence: number
  value_direction: string
  value_ev: number
  cold_score: number
  cold_threshold: number
  is_cold: boolean
  is_strong_cold: boolean
  cold_direction: string
  cold_reason: string
  cold_factors: Record<string, string>
  odds_home: number
  odds_draw: number
  odds_away: number
  implied_home: number
  implied_draw: number
  implied_away: number
  deviation_home: number
  deviation_draw: number
  deviation_away: number
  won: boolean
  profit: number
}

interface BacktestResult {
  strategy: string
  strategy_name: string
  summary: any
  metrics: any
  strategy_summary: any
  trades: TradeDetail[]
}

interface League {
  id: string
  name: string
}

interface TradeFilters {
  dateFrom: string
  dateTo: string
  direction: string
  result: string
  team: string
  coldMin: number | null
  evMin: number | null
}

const STRATEGY_DESCRIPTIONS: Record<string, string> = {
  win_draw_win: '基于三源融合模型推荐，投注最大概率方向（主胜/平局/客胜）',
  cold_surprise: '9因子冷门评分系统，评分达到阈值时投注冷门方向',
  value_bet: '寻找被市场低估的方向，EV为正时投注',
}

const DIRECTION_MAP: Record<string, string> = { home: '主胜', draw: '平局', away: '客胜' }

export default function Backtest() {
  const [form] = Form.useForm()
  const [leagues, setLeagues] = useState<League[]>([])
  const [strategies, setStrategies] = useState<Strategy[]>([])
  const [loading, setLoading] = useState(false)
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState<BacktestResult | null>(null)
  const [tradeFilters, setTradeFilters] = useState<TradeFilters>({
    dateFrom: '', dateTo: '', direction: '', result: '', team: '', coldMin: null, evMin: null,
  })
  const strategy = Form.useWatch('strategy', form)

  // 交易记录筛选
  const filteredTrades = useMemo(() => {
    if (!result) return []
    return result.trades.filter(t => {
      const f = tradeFilters
      if (f.direction && t.direction !== f.direction) return false
      if (f.result === 'win' && !t.won) return false
      if (f.result === 'lose' && t.won) return false
      if (f.dateFrom && t.date < f.dateFrom) return false
      if (f.dateTo && t.date > f.dateTo) return false
      if (f.team.trim()) {
        const kw = f.team.trim().toLowerCase()
        if (!t.home_team.toLowerCase().includes(kw) && !t.away_team.toLowerCase().includes(kw)) return false
      }
      if (f.coldMin != null && (t.cold_score || 0) < f.coldMin) return false
      if (f.evMin != null && (t.value_ev ?? -999) < f.evMin) return false
      return true
    })
  }, [result, tradeFilters])

  const resetTradeFilters = () => {
    setTradeFilters({ dateFrom: '', dateTo: '', direction: '', result: '', team: '', coldMin: null, evMin: null })
  }

  useEffect(() => {
    fetchLeagues()
    fetchStrategies()
  }, [])

  const fetchLeagues = async () => {
    try {
      setLoading(true)
      const res = await axios.get(`${API_BASE}/backtest/leagues`)
      setLeagues(res.data.leagues || [])
    } catch (err) {
      message.error('获取联赛列表失败')
    } finally {
      setLoading(false)
    }
  }

  const fetchStrategies = async () => {
    try {
      const res = await axios.get(`${API_BASE}/backtest/strategies`)
      setStrategies(res.data.strategies || [])
    } catch (err) {
      message.error('获取策略列表失败')
    }
  }

  const runBacktest = async (values: BacktestConfig) => {
    try {
      setRunning(true)
      setResult(null)
      const res = await axios.post(`${API_BASE}/backtest/run`, values, { timeout: 120000 })
      setResult(res.data)
      message.success('回测完成')
    } catch (err: any) {
      message.error(err.response?.data?.detail || '回测失败')
    } finally {
      setRunning(false)
    }
  }

  const defaultConfig: BacktestConfig = {
    predictor: 'real_engine',  // 使用与预测分析一致的逻辑
    strategy: 'win_draw_win',
    league: '挪超',
    start_date: '2024-01-01',
    end_date: '2025-12-31',
    weight_elo: 0.30,
    weight_market: 0.45,
    weight_poisson: 0.25,
    confidence_threshold: 0.45,
    enable_confidence_filter: false,
    min_ev: 0.03,
    enable_value_filter: false,
    odds_min: 1.5,
    odds_max: 5.0,
    enable_odds_filter: false,
    min_cold_score: 5.0,
    require_strong_cold: false,
    stake_amount: 100,
  }

  const roiData = result?.metrics?.roi
  const currentStrategy = result?.strategy || strategy || 'win_draw_win'

  const getResultTag = (won: boolean) => (
    <Tag color={won ? 'success' : 'error'}>{won ? '胜' : '负'}</Tag>
  )

  const getActualResultTag = (result: string) => {
    const map: Record<string, { color: string; text: string }> = {
      home: { color: 'green', text: '主胜' },
      draw: { color: 'orange', text: '平局' },
      away: { color: 'red', text: '客胜' },
    }
    const style = map[result] || { color: 'default', text: result }
    return <Tag color={style.color}>{style.text}</Tag>
  }

  // ==================== 策略专属统计渲染 ====================
  const renderStrategySummary = (summary: any) => {
    if (!summary || Object.keys(summary).length === 0) {
      return <Empty description="暂无策略统计" />
    }
    if (currentStrategy === 'cold_surprise' && summary.by_score_bin) {
      const rows = Object.entries(summary.by_score_bin).map(([bin, v]: [string, any]) => ({
        key: bin,
        bin,
        count: v.count,
        won: v.won,
        winRate: v.win_rate,
      }))
      return (
        <Table
          size="small"
          dataSource={rows}
          pagination={false}
          columns={[
            { title: '冷门评分区间', dataIndex: 'bin', width: 100 },
            { title: '投注场次', dataIndex: 'count', width: 100 },
            { title: '命中', dataIndex: 'won', width: 80 },
            {
              title: '胜率',
              dataIndex: 'winRate',
              render: (v: number) => <span style={{ color: v > 0.4 ? '#3f8600' : '#cf1322' }}>{(v * 100).toFixed(1)}%</span>,
            },
          ]}
        />
      )
    }
    if (currentStrategy === 'value_bet' && summary.by_ev_bin) {
      const rows = Object.entries(summary.by_ev_bin).map(([bin, v]: [string, any]) => ({
        key: bin,
        bin,
        count: v.count,
        won: v.won,
        winRate: v.win_rate,
        roi: v.roi,
        profit: v.profit,
      }))
      return (
        <Table
          size="small"
          dataSource={rows}
          pagination={false}
          columns={[
            { title: 'EV区间', dataIndex: 'bin', width: 90 },
            { title: '投注场次', dataIndex: 'count', width: 90 },
            { title: '命中', dataIndex: 'won', width: 70 },
            {
              title: '胜率',
              dataIndex: 'winRate',
              width: 80,
              render: (v: number) => <span style={{ color: v > 0.4 ? '#3f8600' : '#cf1322' }}>{(v * 100).toFixed(1)}%</span>,
            },
            {
              title: 'ROI',
              dataIndex: 'roi',
              width: 80,
              render: (v: number) => (
                <span style={{ color: v > 0 ? '#3f8600' : '#cf1322', fontWeight: 'bold' }}>
                  {(v * 100).toFixed(1)}%
                </span>
              ),
            },
            {
              title: '净盈亏',
              dataIndex: 'profit',
              width: 80,
              render: (v: number) => (
                <span style={{ color: v > 0 ? '#3f8600' : '#cf1322' }}>
                  {v > 0 ? '+' : ''}{v.toFixed(0)}
                </span>
              ),
            },
          ]}
        />
      )
    }
    if (currentStrategy === 'win_draw_win' && summary.by_direction) {
      const rows = Object.entries(summary.by_direction).map(([dir, v]: [string, any]) => ({
        key: dir,
        dir,
        count: v.count,
        won: v.won,
        winRate: v.win_rate,
      }))
      return (
        <Table
          size="small"
          dataSource={rows}
          pagination={false}
          columns={[
            { title: '投注方向', dataIndex: 'dir', width: 100, render: (d: string) => DIRECTION_MAP[d] || d },
            { title: '投注场次', dataIndex: 'count', width: 100 },
            { title: '命中', dataIndex: 'won', width: 80 },
            {
              title: '胜率',
              dataIndex: 'winRate',
              render: (v: number) => <span style={{ color: v > 0.5 ? '#3f8600' : '#cf1322' }}>{(v * 100).toFixed(1)}%</span>,
            },
          ]}
        />
      )
    }
    return <Descriptions column={1} size="small" items={Object.entries(summary).map(([k, v]) => ({ key: k, label: k, children: typeof v === 'object' ? JSON.stringify(v) : String(v) }))} />
  }

  // ==================== 交易记录表格列 ====================
  const buildColumns = (): any[] => {
    const base: any[] = [
      {
        title: '#',
        dataIndex: 'index',
        width: 50,
        fixed: 'left' as const,
      },
      {
        title: '日期',
        dataIndex: 'date',
        width: 100,
        fixed: 'left' as const,
      },
      {
        title: '比赛',
        width: 160,
        fixed: 'left' as const,
        render: (_: any, record: TradeDetail) => `${record.home_team} vs ${record.away_team}`,
      },
      {
        title: '比分',
        dataIndex: 'score',
        width: 100,
        render: (score: string, record: TradeDetail) => (
          <Space>
            {score}
            {getActualResultTag(record.actual_result)}
          </Space>
        ),
      },
      {
        title: '投注',
        dataIndex: 'direction',
        width: 70,
        render: (dir: string) => <Tag color="purple">{DIRECTION_MAP[dir] || dir}</Tag>,
      },
    ]

    // 冷门策略：冷门评分列
    if (currentStrategy === 'cold_surprise') {
      base.push({
        title: '冷门评分',
        dataIndex: 'cold_score',
        width: 85,
        render: (v: number, record: TradeDetail) => (
          <TooltipWrap record={record}>
            <Tag color={record.is_strong_cold ? 'volcano' : record.is_cold ? 'orange' : 'default'}>
              {v ? v.toFixed(1) : '-'}
            </Tag>
          </TooltipWrap>
        ),
      })
      base.push({
        title: '冷门方向',
        dataIndex: 'cold_direction',
        width: 80,
        render: (d: string) => (d ? <Tag color="red">{DIRECTION_MAP[d] || d}</Tag> : '-'),
      })
    }

    // 价值策略：EV列
    if (currentStrategy === 'value_bet') {
      base.push({
        title: 'EV',
        dataIndex: 'value_ev',
        width: 65,
        render: (v: number) => v !== null ? <span style={{ color: v > 0 ? '#3f8600' : '#cf1322' }}>{v}%</span> : '-',
      })
    }

    base.push(
      {
        title: '赔率',
        dataIndex: 'odds',
        width: 60,
      },
      {
        title: '置信度',
        dataIndex: 'confidence',
        width: 70,
        render: (v: number) => `${v}%`,
      },
      {
        title: '模型概率',
        children: [
          { title: '主胜', dataIndex: 'prob_home', width: 60, render: (v: number) => `${v}%` },
          { title: '平局', dataIndex: 'prob_draw', width: 60, render: (v: number) => `${v}%` },
          { title: '客胜', dataIndex: 'prob_away', width: 60, render: (v: number) => `${v}%` },
        ],
      },
      {
        title: '市场概率',
        children: [
          { title: '主胜', dataIndex: 'implied_home', width: 60, render: (v: number) => v ? `${v}%` : '-' },
          { title: '平局', dataIndex: 'implied_draw', width: 60, render: (v: number) => v ? `${v}%` : '-' },
          { title: '客胜', dataIndex: 'implied_away', width: 60, render: (v: number) => v ? `${v}%` : '-' },
        ],
      },
      {
        title: '策略原因',
        dataIndex: 'strategy_reason',
        width: 200,
        render: (reason: string) => reason || '-',
      },
      {
        title: '结果',
        dataIndex: 'won',
        width: 60,
        fixed: 'right' as const,
        render: (won: boolean) => getResultTag(won),
      },
      {
        title: '盈亏',
        dataIndex: 'profit',
        width: 70,
        fixed: 'right' as const,
        render: (profit: number) => (
          <span style={{ color: profit > 0 ? '#3f8600' : '#cf1322', fontWeight: 'bold' }}>
            {profit > 0 ? '+' : ''}{profit.toFixed(0)}
          </span>
        ),
      },
    )

    return base
  }

  // 冷门评分的Tooltip包装
  const TooltipWrap = ({ record, children }: { record: TradeDetail; children: ReactNode }) => {
    if (!record.cold_reason) return <>{children}</>
    return (
      <span title={record.cold_reason}>
        {children}
      </span>
    )
  }

  return (
    <div>
      <Card
        title="回测系统"
        extra={
          <Space>
            <Tag icon={<ThunderboltOutlined />} color={currentStrategy === 'cold_surprise' ? 'volcano' : 'blue'}>
              {result ? result.strategy_name : STRATEGY_DESCRIPTIONS[strategy || 'win_draw_win'] ? '策略化回测框架' : ''}
            </Tag>
            <Button icon={<ReloadOutlined />} onClick={() => { fetchLeagues(); fetchStrategies() }} loading={loading}>
              刷新
            </Button>
          </Space>
        }
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={defaultConfig}
          onFinish={runBacktest}
        >
          {/* 预测器选择 */}
          <Card size="small" title="预测引擎" style={{ marginBottom: 16 }}>
            <Form.Item name="predictor" noStyle>
              <Radio.Group>
                <Space>
                  <Radio.Button value="real_engine">
                    <span style={{ fontWeight: 'bold' }}>真实引擎</span>
                    <div style={{ fontSize: 11, color: '#888' }}>与预测分析一致（决策仲裁层）</div>
                  </Radio.Button>
                  <Radio.Button value="v3_fusion">
                    <span style={{ fontWeight: 'bold' }}>简化版</span>
                    <div style={{ fontSize: 11, color: '#888' }}>快速回测版本</div>
                  </Radio.Button>
                </Space>
              </Radio.Group>
            </Form.Item>
          </Card>

          {/* 策略选择 */}
          <Card size="small" title="回测策略" style={{ marginBottom: 16 }}>
            <Form.Item name="strategy" noStyle>
              <Radio.Group>
                <Space direction="vertical" style={{ width: '100%' }}>
                  <Row gutter={16}>
                    {(strategies.length > 0 ? strategies : [
                      { name: 'win_draw_win', display_name: '胜平负回测', description: STRATEGY_DESCRIPTIONS.win_draw_win },
                      { name: 'cold_surprise', display_name: '冷门回测', description: STRATEGY_DESCRIPTIONS.cold_surprise },
                      { name: 'value_bet', display_name: '价值投注回测', description: STRATEGY_DESCRIPTIONS.value_bet },
                    ]).map(s => (
                      <Col span={8} key={s.name}>
                        <Radio.Button value={s.name} style={{ width: '100%', height: 'auto', padding: '10px 12px', whiteSpace: 'normal', lineHeight: 1.5 }}>
                          <div style={{ fontWeight: 'bold' }}>{s.display_name}</div>
                          <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>{s.description}</div>
                        </Radio.Button>
                      </Col>
                    ))}
                  </Row>
                </Space>
              </Radio.Group>
            </Form.Item>
          </Card>

          <Row gutter={16}>
            <Col span={6}>
              <Form.Item label="联赛" name="league">
                <Select loading={loading}>
                  {leagues.map(lg => (
                    <Select.Option key={lg.id} value={lg.name}>{lg.name}</Select.Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item label="开始日期" name="start_date">
                <Input type="date" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item label="结束日期" name="end_date">
                <Input type="date" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item label="投注金额" name="stake_amount">
                <InputNumber min={10} step={10} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Card size="small" title="三源融合权重" style={{ marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={8}>
                <Form.Item label="Elo权重" name="weight_elo">
                  <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item label="市场权重" name="weight_market">
                  <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col span={8}>
                <Form.Item label="泊松权重" name="weight_poisson">
                  <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
            </Row>
          </Card>

          {/* 策略参数（按策略动态显示） */}
          <Card size="small" title="策略参数" style={{ marginBottom: 16 }}>
            {strategy === 'cold_surprise' && (
              <Row gutter={16}>
                <Col span={8}>
                  <Form.Item label="冷门评分阈值" name="min_cold_score" extra="9因子评分 ≥ 阈值 判定冷门，5.0=普通冷门，7.0=强冷门">
                    <InputNumber min={0} max={10} step={0.5} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item label="仅投强冷门" name="require_strong_cold" valuePropName="checked" extra="只投评分 ≥ 7.0 的强冷门">
                    <Checkbox />
                  </Form.Item>
                </Col>
              </Row>
            )}
            {strategy === 'value_bet' && (
              <Row gutter={16}>
                <Col span={8}>
                  <Form.Item label="最低EV" name="min_ev" extra="模型概率超过隐含概率的幅度（期望价值）">
                    <InputNumber min={0} max={0.5} step={0.01} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
              </Row>
            )}
            {strategy === 'win_draw_win' && (
              <Row gutter={16}>
                <Col span={8}>
                  <Form.Item label="最低置信度" name="confidence_threshold" extra="模型置信度低于该值不投注">
                    <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
                  </Form.Item>
                </Col>
              </Row>
            )}
            {!strategy && (
              <div style={{ color: '#999', fontSize: 13 }}>选择回测策略后，此处显示对应参数</div>
            )}
          </Card>

          <Card size="small" title="过滤器设置" style={{ marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={6}>
                <Form.Item label="置信度过滤" name="enable_confidence_filter" valuePropName="checked">
                  <Checkbox />
                </Form.Item>
              </Col>
              <Col span={6}>
                <Form.Item label="置信度阈值" name="confidence_threshold">
                  <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col span={6}>
                <Form.Item label="价值过滤" name="enable_value_filter" valuePropName="checked">
                  <Checkbox />
                </Form.Item>
              </Col>
              <Col span={6}>
                <Form.Item label="最低EV" name="min_ev">
                  <InputNumber min={0} max={0.5} step={0.01} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
            </Row>
            <Row gutter={16}>
              <Col span={6}>
                <Form.Item label="赔率过滤" name="enable_odds_filter" valuePropName="checked">
                  <Checkbox />
                </Form.Item>
              </Col>
              <Col span={6}>
                <Form.Item label="最低赔率" name="odds_min">
                  <InputNumber min={1} max={10} step={0.1} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col span={6}>
                <Form.Item label="最高赔率" name="odds_max">
                  <InputNumber min={1} max={20} step={0.1} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
            </Row>
          </Card>

          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            htmlType="submit"
            loading={running}
            size="large"
          >
            开始回测
          </Button>
        </Form>
      </Card>

      {result && (
        <>
          <Card title="回测统计" style={{ marginTop: 16 }}>
            <Row gutter={16}>
              <Col span={4}>
                <Statistic title="总比赛数" value={result.summary.total_matches} />
              </Col>
              <Col span={4}>
                <Statistic title="投注次数" value={result.summary.traded_matches} />
              </Col>
              <Col span={4}>
                <Statistic
                  title="胜率"
                  value={result.summary.win_rate * 100}
                  suffix="%"
                  precision={1}
                  valueStyle={{ color: result.summary.win_rate > 0.4 ? '#3f8600' : '#cf1322' }}
                />
              </Col>
              <Col span={4}>
                <Statistic title="命中" value={result.summary.won_trades} />
              </Col>
              <Col span={4}>
                <Statistic title="未中" value={result.summary.lost_trades} />
              </Col>
              <Col span={4}>
                <Statistic
                  title="ROI"
                  value={roiData?.roi_pct || 0}
                  suffix="%"
                  precision={2}
                  valueStyle={{ color: (roiData?.roi || 0) > 0 ? '#3f8600' : '#cf1322' }}
                />
              </Col>
            </Row>
            {currentStrategy === 'cold_surprise' && (
              <Row gutter={16} style={{ marginTop: 16 }}>
                <Col span={6}>
                  <Statistic
                    title="冷门投注"
                    value={result.summary.cold_count || 0}
                    valueStyle={{ color: '#fa8c16' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="冷门胜率"
                    value={(result.summary.cold_win_rate || 0) * 100}
                    suffix="%"
                    precision={1}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="强冷门投注"
                    value={result.summary.strong_cold_count || 0}
                    valueStyle={{ color: '#d4380d' }}
                  />
                </Col>
                <Col span={6}>
                  <Statistic
                    title="强冷门胜率"
                    value={(result.summary.strong_cold_win_rate || 0) * 100}
                    suffix="%"
                    precision={1}
                  />
                </Col>
              </Row>
            )}
          </Card>

          <Card title={`策略统计 - ${result.strategy_name}`} style={{ marginTop: 16 }} size="small">
            {renderStrategySummary(result.strategy_summary)}
          </Card>

          <Card title="详细交易记录" style={{ marginTop: 16 }} extra={<Tag icon={<TrophyOutlined />}>{filteredTrades.length}/{result.trades.length} 场</Tag>}>
            <Space wrap style={{ marginBottom: 16 }}>
              <Input
                type="date"
                value={tradeFilters.dateFrom || undefined}
                onChange={e => setTradeFilters({ ...tradeFilters, dateFrom: e.target.value })}
                placeholder="开始日期"
                style={{ width: 140 }}
              />
              <Input
                type="date"
                value={tradeFilters.dateTo || undefined}
                onChange={e => setTradeFilters({ ...tradeFilters, dateTo: e.target.value })}
                placeholder="结束日期"
                style={{ width: 140 }}
              />
              <Select
                value={tradeFilters.direction || undefined}
                onChange={v => setTradeFilters({ ...tradeFilters, direction: v || '' })}
                placeholder="投注方向"
                allowClear
                style={{ width: 110 }}
                options={[
                  { value: 'home', label: '主胜' },
                  { value: 'draw', label: '平局' },
                  { value: 'away', label: '客胜' },
                ]}
              />
              <Select
                value={tradeFilters.result || undefined}
                onChange={v => setTradeFilters({ ...tradeFilters, result: v || '' })}
                placeholder="结果"
                allowClear
                style={{ width: 90 }}
                options={[
                  { value: 'win', label: '命中' },
                  { value: 'lose', label: '未中' },
                ]}
              />
              <Input
                value={tradeFilters.team}
                onChange={e => setTradeFilters({ ...tradeFilters, team: e.target.value })}
                placeholder="搜索球队"
                allowClear
                style={{ width: 160 }}
              />
              {currentStrategy === 'cold_surprise' && (
                <InputNumber
                  value={tradeFilters.coldMin}
                  onChange={v => setTradeFilters({ ...tradeFilters, coldMin: v })}
                  placeholder="冷门评分≥"
                  min={0}
                  max={10}
                  step={0.5}
                  style={{ width: 130 }}
                />
              )}
              {currentStrategy === 'value_bet' && (
                <InputNumber
                  value={tradeFilters.evMin}
                  onChange={v => setTradeFilters({ ...tradeFilters, evMin: v })}
                  placeholder="EV≥%"
                  min={0}
                  step={1}
                  style={{ width: 110 }}
                />
              )}
              <Button icon={<ClearOutlined />} onClick={resetTradeFilters}>重置</Button>
            </Space>
            <Table
              dataSource={filteredTrades}
              columns={buildColumns()}
              rowKey="index"
              size="small"
              scroll={{ x: 1500 }}
              pagination={{ pageSize: 50, showSizeChanger: true, pageSizeOptions: ['20', '50', '100', '200'] }}
              rowClassName={(record) => record.won ? 'backtest-win' : 'backtest-lose'}
            />
          </Card>
        </>
      )}

      <style>{`
        .backtest-win { background-color: #f6ffed; }
        .backtest-lose { background-color: #fff2f0; }
        .ant-radio-button-wrapper { height: auto !important; }
      `}</style>
    </div>
  )
}
