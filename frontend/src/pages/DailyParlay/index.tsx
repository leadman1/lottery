/**
 * 每日2串1自动投注页面
 * - 今日组合展示 + 资金模式切换（固定/回本追盈）
 * - 轮次进度追踪 + 台账统计 + 历史记录
 */
import { useState, useEffect, useCallback } from 'react'
import {
  Card, Row, Col, Button, Table, Tag, Space, Statistic, Progress,
  Radio, InputNumber, Empty, Spin, message, Tooltip, Divider, Alert,
} from 'antd'
import {
  ThunderboltOutlined, ReloadOutlined, RocketOutlined,
  TrophyOutlined, DollarOutlined, FireOutlined, AimOutlined,
  SafetyOutlined, SettingOutlined,
} from '@ant-design/icons'
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

interface MatchLeg {
  match_id: number
  league: string
  home_team: string
  away_team: string
  match_time: string | null
  direction: string
  direction_cn: string
  odds: number
  prob: number
  confidence: number
}

interface Candidate {
  match_id: number
  league: string
  home_team: string
  away_team: string
  match_time: string | null
  direction: string
  direction_cn: string
  prob_home: number
  prob_draw: number
  prob_away: number
  direction_prob: number
  confidence: number
  prob_diff: number
  odds_home: number | null
  odds_draw: number | null
  odds_away: number | null
  direction_odds: number
  score: number
  tiers_passed: string[]
  status: string
  reason: string
}

interface ParlayRecord {
  id: number
  combo_id: string
  combo_type: string
  total_odds: number
  confidence: number
  matches: MatchLeg[]
  status: string
  stake: number
  profit: number
  bet_date: string
  bet_mode: string
  round_id: number | null
  round_index: number | null
  cumulative_loss: number
  round_result: string | null
  created_at: string | null
  settled_at: string | null
}

interface TodayData {
  date: string
  config: ConfigData
  record: ParlayRecord | null
  round_state: {
    round_id: number
    round_index: number
    cumulative_loss: number
    prev_invested: number
    continue_round: boolean
  }
  next_stake_preview: {
    stake: number
    cumulative_loss: number
    round_id: number
    round_index: number
  }
}

interface ConfigData {
  bet_mode: string
  base_stake: number
  target_profit: number
  max_round_losses: number
}

interface StatsData {
  total_bets: number
  settled_bets: number
  pending_bets: number
  wins: number
  hit_rate: number
  total_stake: number
  total_profit: number
  roi: number
  max_losing_streak: number
  current_losing_streak: number
  rounds_total: number
  rounds_won: number
  rounds_stopped: number
  round_win_rate: number
  current_round: {
    round_id: number
    round_index: number
    cumulative_loss: number
    continue_round: boolean
  }
  config: ConfigData
}

const DIR_COLORS: Record<string, string> = { home: 'red', draw: 'blue', away: 'green' }
const STATUS_MAP: Record<string, { text: string; color: string }> = {
  pending: { text: '待开奖', color: 'processing' },
  won: { text: '命中', color: 'success' },
  lost: { text: '未中', color: 'error' },
}

export default function DailyParlay() {
  const [today, setToday] = useState<TodayData | null>(null)
  const [stats, setStats] = useState<StatsData | null>(null)
  const [records, setRecords] = useState<ParlayRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [settling, setSettling] = useState(false)
  const [savingConfig, setSavingConfig] = useState(false)
  const [editConfig, setEditConfig] = useState<ConfigData | null>(null)
  const [showCandidates, setShowCandidates] = useState(false)
  const [candidates, setCandidates] = useState<Candidate[]>([])
  const [loadingCandidates, setLoadingCandidates] = useState(false)

  const fetchAll = useCallback(async () => {
    setLoading(true)
    try {
      const [t, s, r] = await Promise.all([
        api.get('/daily-parlay/today'),
        api.get('/daily-parlay/stats'),
        api.get('/daily-parlay/records'),
      ])
      setToday(t.data)
      setStats(s.data)
      setRecords(r.data.records || [])
      setEditConfig(t.data.config)
    } catch (e) {
      message.error('加载每日2串1数据失败')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchAll() }, [fetchAll])

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      const res = await api.post('/daily-parlay/generate')
      if (res.data.generated) {
        message.success('今日2串1已生成')
      } else {
        message.warning(res.data.message || '未能生成')
      }
      fetchAll()
    } catch (e) {
      message.error('生成失败')
    } finally {
      setGenerating(false)
    }
  }

  const handleSettle = async () => {
    setSettling(true)
    try {
      const res = await api.post('/daily-parlay/settle')
      message.success(`结算完成：${res.data.settled_count} 单`)
      fetchAll()
    } catch (e) {
      message.error('结算失败')
    } finally {
      setSettling(false)
    }
  }

  const handleSaveConfig = async () => {
    if (!editConfig) return
    setSavingConfig(true)
    try {
      await api.post('/daily-parlay/config', editConfig)
      message.success('配置已保存')
      fetchAll()
    } catch (e) {
      message.error('保存配置失败')
    } finally {
      setSavingConfig(false)
    }
  }

  const toggleCandidates = async () => {
    if (showCandidates) {
      setShowCandidates(false)
      return
    }
    setShowCandidates(true)
    if (candidates.length > 0) return
    setLoadingCandidates(true)
    try {
      const res = await api.get('/daily-parlay/candidates')
      setCandidates(res.data.candidates || [])
    } catch (e) {
      message.error('加载候选数据失败')
    } finally {
      setLoadingCandidates(false)
    }
  }

  const record = today?.record
  const isRecovery = (editConfig?.bet_mode ?? 'fixed') === 'recovery'

  const columns = [
    { title: '日期', dataIndex: 'bet_date', width: 100 },
    {
      title: '组合', key: 'combo', render: (_: unknown, r: ParlayRecord) => (
        <Space direction="vertical" size={0}>
          {(r.matches || []).map((leg, i) => (
            <span key={i} style={{ fontSize: 12 }}>
              {leg.home_team} vs {leg.away_team}
              <Tag color={DIR_COLORS[leg.direction]} style={{ marginLeft: 6 }}>{leg.direction_cn}</Tag>
              <span style={{ color: '#888' }}>@{leg.odds}</span>
            </span>
          ))}
        </Space>
      ),
    },
    { title: '总赔率', dataIndex: 'total_odds', width: 80, render: (v: number) => <b>{v?.toFixed(2)}</b> },
    {
      title: '投入', dataIndex: 'stake', width: 80,
      render: (v: number) => <span style={{ color: '#1890ff', fontWeight: 600 }}>¥{v}</span>,
    },
    {
      title: '状态', dataIndex: 'status', width: 80,
      render: (v: string) => {
        const s = STATUS_MAP[v] || { text: v, color: 'default' }
        return <Tag color={s.color}>{s.text}</Tag>
      },
    },
    {
      title: '盈利', dataIndex: 'profit', width: 90,
      render: (v: number, r: ParlayRecord) => r.status === 'pending'
        ? <span style={{ color: '#ccc' }}>-</span>
        : <span style={{ color: v >= 0 ? '#52c41a' : '#ff4d4f', fontWeight: 600 }}>
            {v >= 0 ? '+' : ''}{v.toFixed(2)}
          </span>,
    },
    {
      title: '轮次', key: 'round', width: 90,
      render: (_: unknown, r: ParlayRecord) => r.bet_mode === 'recovery' && r.round_id ? (
        <Tooltip title={
          r.round_result === 'won' ? '本轮已盈利结束'
          : r.round_result === 'stop_loss' ? '本轮触发止损'
          : '本轮进行中'
        }>
          <Tag color={r.round_result === 'won' ? 'green' : r.round_result === 'stop_loss' ? 'red' : 'blue'}>
            轮{r.round_id}-第{r.round_index}单
          </Tag>
        </Tooltip>
      ) : <span style={{ color: '#ccc' }}>固定</span>,
    },
    {
      title: '模式', dataIndex: 'bet_mode', width: 80,
      render: (v: string) => v === 'recovery' ? <Tag color="purple">回本追盈</Tag> : <Tag>固定</Tag>,
    },
  ]

  return (
    <Spin spinning={loading}>
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
          <h2 style={{ margin: 0 }}>
            <FireOutlined style={{ marginRight: 8 }} />
            每日2串1
            <span style={{ fontSize: 13, color: '#888', marginLeft: 12 }}>
              每天自动生成1单 · 赛果采集后自动结算
            </span>
          </h2>
          <Space>
            <Button icon={<SafetyOutlined />} onClick={handleSettle} loading={settling}>手动结算</Button>
            <Button icon={<ReloadOutlined />} onClick={fetchAll}>刷新</Button>
            <Button onClick={toggleCandidates}>
              {showCandidates ? '收起候选' : '查看候选'}
            </Button>
            <Button type="primary" icon={<RocketOutlined />} onClick={handleGenerate} loading={generating}>
              生成今日组合
            </Button>
          </Space>
        </div>

        {/* 统计卡片 */}
        {stats && (
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={4}>
              <Card size="small">
                <Statistic title="总投注" value={stats.total_bets} suffix={`单 (${stats.pending_bets}待开奖)`} valueStyle={{ fontSize: 20 }} />
              </Card>
            </Col>
            <Col span={4}>
              <Card size="small">
                <Statistic
                  title="命中率" value={(stats.hit_rate * 100).toFixed(1)} suffix="%"
                  valueStyle={{ color: stats.hit_rate >= 0.35 ? '#52c41a' : '#333', fontSize: 20 }}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card size="small">
                <Statistic
                  title="累计盈亏" value={stats.total_profit} precision={2} prefix="¥"
                  valueStyle={{ color: stats.total_profit >= 0 ? '#52c41a' : '#ff4d4f', fontSize: 20 }}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card size="small">
                <Statistic
                  title="轮胜率" value={(stats.round_win_rate * 100).toFixed(1)} suffix="%"
                  valueStyle={{ color: '#722ed1', fontSize: 20 }}
                />
                <div style={{ fontSize: 11, color: '#888' }}>
                  {stats.rounds_won}胜 / {stats.rounds_stopped}止损 / 共{stats.rounds_total}轮
                </div>
              </Card>
            </Col>
            <Col span={4}>
              <Card size="small">
                <Statistic title="总投入" value={stats.total_stake} precision={2} prefix="¥" valueStyle={{ fontSize: 20 }} />
              </Card>
            </Col>
            <Col span={4}>
              <Card size="small">
                <Statistic
                  title="最大连黑" value={stats.max_losing_streak} suffix="单"
                  valueStyle={{ color: stats.max_losing_streak >= 5 ? '#ff4d4f' : '#333', fontSize: 20 }}
                />
                <div style={{ fontSize: 11, color: '#888' }}>当前连黑 {stats.current_losing_streak} 单</div>
              </Card>
            </Col>
          </Row>
        )}

        <Row gutter={16}>
          {/* 今日组合 */}
          <Col span={14}>
            <Card
              title={<span><AimOutlined /> 今日组合（{today?.date}）</span>}
              size="small"
              style={{ marginBottom: 16 }}
              extra={record && STATUS_MAP[record.status] && (
                <Tag color={STATUS_MAP[record.status].color}>{STATUS_MAP[record.status].text}</Tag>
              )}
            >
              {record ? (
                <div>
                  {(record.matches || []).map((leg, i) => (
                    <div key={i} style={{
                      padding: '10px 12px', marginBottom: 8,
                      background: '#fafafa', borderRadius: 6,
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                    }}>
                      <div>
                        <div style={{ fontWeight: 600 }}>
                          {leg.home_team} <span style={{ color: '#ccc' }}>vs</span> {leg.away_team}
                        </div>
                        <div style={{ fontSize: 12, color: '#888' }}>
                          {leg.league} · {leg.match_time ? leg.match_time.replace('T', ' ').slice(0, 16) : ''}
                          · 置信度 {(leg.confidence * 100).toFixed(0)}%
                        </div>
                      </div>
                      <Space>
                        <Tag color={DIR_COLORS[leg.direction]} style={{ fontSize: 13 }}>{leg.direction_cn}</Tag>
                        <b>@{leg.odds}</b>
                      </Space>
                    </div>
                  ))}
                  <Divider style={{ margin: '8px 0' }} />
                  <Row gutter={16}>
                    <Col span={6}>
                      <Statistic title="组合赔率" value={record.total_odds} precision={2} valueStyle={{ color: '#1890ff' }} />
                    </Col>
                    <Col span={6}>
                      <Statistic title="投入金额" value={record.stake} prefix="¥" valueStyle={{ color: '#722ed1' }} />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="命中可得" value={record.stake * record.total_odds} prefix="¥" precision={2}
                        valueStyle={{ color: '#52c41a' }}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="盈利结果" value={record.status === 'pending' ? 0 : record.profit}
                        prefix="¥" precision={2}
                        valueStyle={{ color: record.status === 'pending' ? '#ccc' : record.profit >= 0 ? '#52c41a' : '#ff4d4f' }}
                      />
                    </Col>
                  </Row>
                  {isRecovery && record.cumulative_loss > 0 && (
                    <Alert
                      type="warning" showIcon style={{ marginTop: 8 }}
                      message={`追损投注：累计亏损 ¥${record.cumulative_loss}，下一单投入 ¥${record.stake}，命中即盈利，本轮结束`}
                    />
                  )}
                </div>
              ) : (
                <Empty description="今日组合尚未生成（预测完成后自动生成，或点击右上角按钮手动生成）" />
              )}
            </Card>

            {/* 轮次进度（回本追盈模式） */}
            {isRecovery && today && (
              <Card title={<span><TrophyOutlined /> 当前轮次进度（回本追盈）</span>} size="small" style={{ marginBottom: 16 }}>
                <Row gutter={16}>
                  <Col span={5}>
                    <Statistic
                      title="轮次"
                      value={today.round_state.continue_round ? today.round_state.round_id : today.next_stake_preview.round_id}
                      prefix="第" suffix="轮"
                    />
                  </Col>
                  <Col span={5}>
                    <Statistic
                      title="本轮已投"
                      value={today.round_state.continue_round ? today.round_state.round_index - 1 : 0}
                      suffix={`单 / ${editConfig?.max_round_losses || 8}单`}
                    />
                  </Col>
                  <Col span={5}>
                    <Statistic
                      title="累计亏损"
                      value={today.round_state.cumulative_loss || 0}
                      prefix="¥" precision={2}
                      valueStyle={{ color: (today.round_state.cumulative_loss || 0) > 0 ? '#ff4d4f' : '#52c41a' }}
                    />
                  </Col>
                  <Col span={5}>
                    <Statistic
                      title="下一单投入"
                      value={today.next_stake_preview.stake}
                      prefix="¥" precision={2}
                      valueStyle={{ color: '#722ed1', fontWeight: 'bold' }}
                    />
                  </Col>
                  <Col span={4}>
                    <Statistic
                      title="基础金额"
                      value={editConfig?.base_stake || 10}
                      prefix="¥" precision={2}
                      valueStyle={{ color: '#666' }}
                    />
                  </Col>
                </Row>
                <div style={{ marginTop: 12, fontSize: 12, color: '#888', background: '#f5f5f5', padding: '8px 12px', borderRadius: 4 }}>
                  <b>核心逻辑：</b>累计亏损 = 前面累计投入，命中即盈利，本轮结束<br/>
                  <b>投入公式：</b>下一单投入 = ceil(累计亏损 ÷ (赔率-1)) + 1（确保有盈利）
                </div>
                <Progress
                  percent={Math.min(100, Math.round(
                    (today.round_state.continue_round ? today.round_state.round_index - 1 : 0)
                    / (editConfig?.max_round_losses || 8) * 100
                  ))}
                  strokeColor={(today.round_state.cumulative_loss || 0) > 0 ? '#ff4d4f' : '#52c41a'}
                  format={(p) => `连黑 ${(today.round_state.continue_round ? today.round_state.round_index - 1 : 0)}/${editConfig?.max_round_losses || 8} 单`}
                  style={{ marginTop: 8 }}
                />
              </Card>
            )}
          </Col>

          {/* 配置面板 */}
          <Col span={10}>
            <Card title={<span><SettingOutlined /> 资金策略配置</span>} size="small" style={{ marginBottom: 16 }}>
              {editConfig && (
                <div>
                  <div style={{ marginBottom: 12 }}>
                    <div style={{ marginBottom: 6, color: '#666' }}>投注模式</div>
                    <Radio.Group
                      value={editConfig.bet_mode}
                      onChange={(e) => setEditConfig({ ...editConfig, bet_mode: e.target.value })}
                    >
                      <Radio.Button value="fixed">固定金额</Radio.Button>
                      <Radio.Button value="recovery">回本追盈</Radio.Button>
                    </Radio.Group>
                  </div>
                  <Row gutter={12}>
                    <Col span={12}>
                      <div style={{ marginBottom: 6, color: '#666' }}>基础金额（元/单）</div>
                      <InputNumber
                        min={1} max={10000} value={editConfig.base_stake}
                        onChange={(v) => setEditConfig({ ...editConfig, base_stake: v ?? 10 })}
                        style={{ width: '100%' }}
                      />
                    </Col>
                    {isRecovery && (
                      <>
                        <Col span={12}>
                          <div style={{ marginBottom: 6, color: '#666' }}>目标盈利（元）</div>
                          <InputNumber
                            min={1} max={1000} value={editConfig.target_profit}
                            onChange={(v) => setEditConfig({ ...editConfig, target_profit: v ?? 1 })}
                            style={{ width: '100%' }}
                          />
                        </Col>
                        <Col span={12} style={{ marginTop: 12 }}>
                          <div style={{ marginBottom: 6, color: '#666' }}>连黑止损上限（单）</div>
                          <InputNumber
                            min={2} max={20} value={editConfig.max_round_losses}
                            onChange={(v) => setEditConfig({ ...editConfig, max_round_losses: v ?? 8 })}
                            style={{ width: '100%' }}
                          />
                        </Col>
                      </>
                    )}
                  </Row>
                  <Button
                    type="primary" block style={{ marginTop: 12 }}
                    onClick={handleSaveConfig} loading={savingConfig}
                  >
                    保存配置
                  </Button>
                  <div style={{ fontSize: 12, color: '#999', marginTop: 8 }}>
                    {isRecovery
                      ? '回本追盈：投入 = ceil(累计亏损 ÷ (赔率-1)) + 1，命中即盈利，本轮结束；连黑达到上限自动止损开启新轮。'
                      : '固定模式：每天固定投入基础金额，盈亏独立统计。'}
                  </div>
                </div>
              )}
            </Card>

            <Card title={<span><DollarOutlined /> 资金概览</span>} size="small">
              {stats && (
                <div style={{ fontSize: 13, lineHeight: 2 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#888' }}>已结算投入</span>
                    <b>¥{(stats as any).settled_stake?.toFixed(2)}</b>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#888' }}>命中单数</span>
                    <b style={{ color: '#52c41a' }}>{stats.wins} / {stats.settled_bets}</b>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#888' }}>ROI</span>
                    <b style={{ color: stats.roi >= 0 ? '#52c41a' : '#ff4d4f' }}>
                      {(stats.roi * 100).toFixed(1)}%
                    </b>
                  </div>
                </div>
              )}
            </Card>
          </Col>
        </Row>

        {/* 历史台账 */}
        <Card title={<span><ThunderboltOutlined /> 历史台账</span>} size="small">
          <Table
            columns={columns}
            dataSource={records}
            rowKey="id"
            size="small"
            pagination={{ pageSize: 15, showTotal: (t) => `共 ${t} 条` }}
          />
        </Card>

        {/* 组单规则说明 */}
        <Card title={<span><SettingOutlined /> 组单规则说明</span>} size="small" style={{ marginTop: 16 }}>
          <div style={{ fontSize: 13, lineHeight: 1.9, color: '#555' }}>
            <Alert
              message="每日2串1自动生成，每天稳定输出1单。predict-all 预测完成后自动触发，也可手动点击「生成今日组合」。"
              type="info" showIcon style={{ marginBottom: 16 }}
            />
            <div style={{ marginBottom: 12 }}>
              <b style={{ color: '#333' }}>▍ 候选收集</b>
              <ul style={{ margin: '6px 0 6px 20px', padding: 0 }}>
                <li>当日 <Tag>scheduled</Tag> 状态比赛，有预测记录 + 有赔率</li>
                <li>每场取模型概率最高的胜/平/负方向作为投注方向</li>
                <li>综合评分 = 方向概率 × 置信度</li>
              </ul>
            </div>
            <div style={{ marginBottom: 12 }}>
              <b style={{ color: '#333' }}>▍ 分级兜底选2场</b>
              <table cellSpacing="0" cellPadding="6" style={{ width: '100%', border: '1px solid #f0f0f0', marginTop: 6, fontSize: 12 }}>
                <thead>
                  <tr style={{ background: '#fafafa' }}>
                    <th style={{ borderBottom: '1px solid #f0f0f0' }}>档位</th>
                    <th style={{ borderBottom: '1px solid #f0f0f0' }}>条件</th>
                    <th style={{ borderBottom: '1px solid #f0f0f0' }}>说明</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td style={{ borderBottom: '1px solid #f0f0f0' }}><Tag color="blue">中等置信度</Tag></td>
                    <td style={{ borderBottom: '1px solid #f0f0f0' }}>45% ≤ 置信度 &lt; 55%</td>
                    <td style={{ borderBottom: '1px solid #f0f0f0' }}><b>主要选择</b></td>
                  </tr>
                  <tr>
                    <td style={{ borderBottom: '1px solid #f0f0f0' }}><Tag color="orange">扩展范围</Tag></td>
                    <td style={{ borderBottom: '1px solid #f0f0f0' }}>40% ≤ 置信度 &lt; 60%</td>
                    <td style={{ borderBottom: '1px solid #f0f0f0' }}>中等置信度不足时扩展</td>
                  </tr>
                  <tr>
                    <td><Tag color="purple">保底范围</Tag></td>
                    <td>35% ≤ 置信度 &lt; 65%</td>
                    <td>最后保底</td>
                  </tr>
                </tbody>
              </table>
              <div style={{ marginTop: 6, color: '#888', fontSize: 12 }}>
                只选择中等置信度（45%-55%）的比赛，按综合评分排序，同联赛同时开赛需排除一组。
              </div>
            </div>
            <div style={{ marginBottom: 12 }}>
              <b style={{ color: '#333' }}>▍ 资金策略</b>
              <ul style={{ margin: '6px 0 6px 20px', padding: 0 }}>
                <li><b>固定模式：</b>每单固定投入基础金额（默认10元），盈亏独立统计</li>
                <li><b>回本追盈模式：</b>
                  <ul style={{ margin: '4px 0 4px 16px' }}>
                    <li>累计亏损 = 前面累计投入</li>
                    <li>投入公式：<code>投入 = ceil(累计亏损 ÷ (赔率-1)) + 1</code>，确保命中后有盈利</li>
                    <li>命中即盈利，本轮结束，下一轮从基础金额重新开始</li>
                    <li>连黑达到上限（默认8单）自动止损，接受亏损后开启新轮</li>
                  </ul>
                </li>
              </ul>
            </div>
            <div>
              <b style={{ color: '#333' }}>▍ 结算</b>
              <ul style={{ margin: '6px 0 0 20px', padding: 0 }}>
                <li>赛果采集（竞彩爬虫或手动录入比分）后<Tag>自动结算</Tag>，无需手动操作</li>
                <li>两场全部命中 = <Tag color="green">won</Tag>（盈利 = 投入 × 赔率 − 投入）</li>
                <li>任一未中 = <Tag color="red">lost</Tag>（亏损 = −投入）</li>
              </ul>
            </div>
          </div>
        </Card>

        {/* 候选详情审核 */}
        {showCandidates && (
          <Card
            title="候选比赛详情（按综合评分排序）"
            size="small"
            extra={
              <Button size="small" onClick={toggleCandidates}>收起</Button>
            }
            style={{ marginTop: 16 }}
          >
            <Spin spinning={loadingCandidates}>
              {candidates.length === 0 && !loadingCandidates && (
                <Empty description="当天无候选比赛或无可用数据" />
              )}
              {candidates.length > 0 && (
                <Table
                  dataSource={candidates}
                  rowKey="match_id"
                  size="small"
                  pagination={false}
                  scroll={{ x: 1100 }}
                  rowClassName={(r) =>
                    r.status === 'selected'
                      ? 'ant-table-row-selected'
                      : ''
                  }
                  columns={[
                    {
                      title: '序号',
                      key: 'index',
                      width: 60,
                      fixed: 'left',
                      render: (_: unknown, r: Candidate, idx: number) => idx + 1,
                    },
                    {
                      title: '状态',
                      dataIndex: 'status',
                      width: 100,
                      fixed: 'left',
                      render: (v: string) => {
                        if (v === 'selected') return <Tag color="green">选中</Tag>
                        if (v === 'candidate') return <Tag color="blue">候选</Tag>
                        if (v === 'extended') return <Tag color="orange">扩展</Tag>
                        if (v === 'high_conf') return <Tag color="purple">高置信</Tag>
                        if (v === 'low_conf') return <Tag color="cyan">低置信</Tag>
                        return <Tag color="default">偏低</Tag>
                      },
                    },
                    {
                      title: '联赛',
                      dataIndex: 'league',
                      width: 90,
                      fixed: 'left',
                    },
                    {
                      title: '比赛',
                      key: 'match',
                      width: 160,
                      fixed: 'left',
                      render: (_: unknown, r: Candidate) => (
                        <span>{r.home_team} vs {r.away_team}</span>
                      ),
                    },
                    {
                      title: '开赛',
                      dataIndex: 'match_time',
                      width: 140,
                      render: (v: string) => v ? v.replace('T', ' ') : '-',
                    },
                    {
                      title: '模型概率',
                      key: 'probs',
                      width: 220,
                      render: (_: unknown, r: Candidate) => (
                        <span>
                          <span style={{ color: '#e54d42' }}>胜 {r.prob_home.toFixed(2)}</span>
                          {' '}
                          <span style={{ color: '#4b7d3f' }}>平 {r.prob_draw.toFixed(2)}</span>
                          {' '}
                          <span style={{ color: '#2c6aa0' }}>负 {r.prob_away.toFixed(2)}</span>
                        </span>
                      ),
                    },
                    {
                      title: '投注方向',
                      key: 'direction',
                      width: 100,
                      render: (_: unknown, r: Candidate) => (
                        <>
                          <Tag color={DIR_COLORS[r.direction]}>{r.direction_cn}</Tag>
                          <span style={{ color: '#888' }}>@{r.direction_odds?.toFixed(2)}</span>
                        </>
                      ),
                    },
                    {
                      title: '置信度',
                      dataIndex: 'confidence',
                      width: 75,
                      render: (v: number) => {
                        const color = v >= 0.55 ? '#52c41a' : v >= 0.45 ? '#faad14' : '#ff4d4f'
                        return <span style={{ color }}>{v != null ? (v * 100).toFixed(1) + '%' : '-'}</span>
                      },
                    },
                    {
                      title: '概率差',
                      dataIndex: 'prob_diff',
                      width: 75,
                      render: (v: number) => {
                        const color = v >= 0.10 ? '#52c41a' : v >= 0 ? '#faad14' : '#ff4d4f'
                        return <span style={{ color }}>{v != null ? (v * 100).toFixed(1) + '%' : '-'}</span>
                      },
                    },
                    {
                      title: '综合评分',
                      dataIndex: 'score',
                      width: 90,
                      render: (v: number) => <b>{v?.toFixed(4)}</b>,
                    },
                    {
                      title: '档位',
                      key: 'tiers',
                      width: 120,
                      render: (_: unknown, r: Candidate) => (
                        <>
                          {r.tiers_passed?.includes('tier2') && <Tag color="blue">中等置信度</Tag>}
                          {r.tiers_passed?.includes('tier1') && <Tag color="green">高置信度</Tag>}
                          {r.tiers_passed?.includes('tier3') && <Tag color="purple">保底</Tag>}
                        </>
                      ),
                    },
                    {
                      title: '落选原因',
                      dataIndex: 'reason',
                      width: 220,
                      render: (v: string, r: Candidate) => (
                        <span style={{ color: r.status === 'selected' ? '#52c41a' : '#ff4d4f', fontSize: 12 }}>
                          {v}
                        </span>
                      ),
                    },
                  ]}
                />
              )}
            </Spin>
          </Card>
        )}
      </div>
    </Spin>
  )
}
