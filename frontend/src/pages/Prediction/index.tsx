import { useState, useEffect, useCallback, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Row, Col, Button, Table, Tag, Space, Progress, Statistic,
  message, Tooltip, Badge, Descriptions, Tabs,
} from 'antd'
import {
  ThunderboltOutlined, ReloadOutlined, TrophyOutlined,
  AimOutlined, RiseOutlined, EyeOutlined, BarChartOutlined,
  ExclamationCircleOutlined, WarningOutlined,
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'
import PredictionRules from './components/PredictionRules'

const api = axios.create({ baseURL: '/api' })

interface ValueBetResult {
    has_value: boolean
    best_direction: string | null
    summary?: string
    directions?: Record<string, {
        model_prob: number
        market_prob: number
        implied_prob?: number
        bias?: number
        ev: number
        vr: number
    }>
}

interface ColdSurpriseResult {
    score: number
    is_cold: boolean
    factors?: string[]
}

interface PredictionItem {
    match_id: number
    league: string
    period: string  // 期次 如 260811
    match_num: string  // 编号 如 周二001
    league_code?: string
    is_kleague?: boolean
    home_team: string
    away_team: string
    match_time: string
    home_win_prob: number
    draw_prob: number
    away_win_prob: number
    predicted_score: string
    over_2_5_prob: number
    confidence: number
    recommendation: string
    predicted_direction?: string  // 预测方向：home_win/draw/away_win
    ev?: number
    ev_pass?: boolean
    value_bet?: ValueBetResult | string | null
    cold_surprise?: ColdSurpriseResult | string | null
    trap_alert?: string | null
  odds?: {
    home_win?: number
    draw?: number
    away_win?: number
    handicap_home_win?: number
    handicap_draw?: number
    handicap_away_win?: number
    handicap?: string
  }
  six_dimension?: {
    direction: string
    over_under: string
    handicap: string
    score: string
    half_full_time: string
  }
}

// 轮次分组
interface RoundGroup {
  period: string
  round_name: string
  count: number
  matches: PredictionItem[]
}

export default function Prediction() {
  const navigate = useNavigate()
  const [predictions, setPredictions] = useState<PredictionItem[]>([])
  const [loading, setLoading] = useState(false)
  const [predicting, setPredicting] = useState(false)
  const [modelVersion, setModelVersion] = useState('')
  const [accuracyStats, setAccuracyStats] = useState<{
    strong: { name: string; total: number; correct: number; hit_rate: number }
    normal: { name: string; total: number; correct: number; hit_rate: number }
    other: { name: string; total: number; correct: number; hit_rate: number }
    discovery: { name: string; total: number; correct: number; hit_rate: number }
  } | null>(null)

  const fetchPredictions = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await api.post('/predictions/predict-all')
      setPredictions(data.predictions || [])
      setModelVersion(data.model_version || '')
      if (data.total > 0) {
        message.success(`已完成 ${data.total} 场比赛预测`)
      }
    } catch {
      message.error('预测失败')
    } finally {
      setLoading(false)
      setPredicting(false)
    }
  }, [])

  useEffect(() => {
    fetchPredictions()
    fetchAccuracyStats()
  }, [])

  const fetchAccuracyStats = async () => {
    try {
      const { data } = await api.get('/predictions/accuracy/by-recommendation')
      setAccuracyStats(data)
    } catch {
      // ignore
    }
  }

  const handlePredict = () => {
    setPredicting(true)
    fetchPredictions()
  }

  // 按轮次分组
  const roundGroups: RoundGroup[] = useMemo(() => {
    const groups: Record<string, RoundGroup> = {}
    
    for (const p of predictions) {
      // 从 match_num 提取轮次名称 如 "周二001" -> "周二"
      const matchNum = p.match_num || ''
      const roundMatch = matchNum.match(/^([周日月火水木金土]+)/)
      const roundName = roundMatch ? roundMatch[1] : '未知'
      const period = p.period || 'unknown'
      const key = `${period}_${roundName}`
      
      if (!groups[key]) {
        groups[key] = { period, round_name: roundName, count: 0, matches: [] }
      }
      groups[key].matches.push(p)
      groups[key].count++
    }
    
    // 每个轮次内按时间排序
    for (const key in groups) {
      groups[key].matches.sort((a, b) => (a.match_time || '').localeCompare(b.match_time || ''))
    }
    
    // 按期次和轮次排序
    return Object.values(groups).sort((a, b) => {
      if (a.period !== b.period) return b.period.localeCompare(a.period)
      const order = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
      return order.indexOf(a.round_name) - order.indexOf(b.round_name)
    })
  }, [predictions])

  const recColor = (rec: string) => {
    if (rec.includes('强烈')) return 'red'
    if (rec.includes('推荐')) return 'blue'
    return 'default'
  }

  const columns = [
    {
      title: '联赛',
      dataIndex: 'league',
      width: 90,
      render: (_: unknown, r: PredictionItem) => (
        <Space direction="vertical" size={0}>
          <Tag color={r.is_kleague ? 'red' : 'blue'}>{r.league}</Tag>
          {r.is_kleague && <Tag color="orange" style={{ fontSize: 10 }}>K联赛</Tag>}
        </Space>
      ),
    },
    {
      title: '比赛',
      key: 'match',
      width: 200,
      render: (_: unknown, r: PredictionItem) => (
        <span>
          <b>{r.home_team}</b> <span style={{ color: '#ccc' }}>vs</span> <b>{r.away_team}</b>
          <div style={{ fontSize: 11, color: '#999' }}>{dayjs(r.match_time).format('MM-DD HH:mm')}</div>
        </span>
      ),
    },
    {
      title: '胜平负赔率',
      key: 'win_draw_lose_odds',
      width: 200,
      render: (_: unknown, r: PredictionItem) => {
        const odds = r.odds
        if (!odds || !odds.home_win) {
          return <span style={{ color: '#ccc' }}>-</span>
        }
        return (
          <Space size={4}>
            <Tooltip title={`主胜赔率 ${odds.home_win}`}>
              <Tag color={parseFloat(String(odds.home_win)) < 2 ? 'green' : 'default'}>
                主{odds.home_win}
              </Tag>
            </Tooltip>
            <Tooltip title={`平局赔率 ${odds.draw}`}>
              <Tag color={parseFloat(String(odds.draw)) < 3 ? 'orange' : 'default'}>
                平{odds.draw}
              </Tag>
            </Tooltip>
            <Tooltip title={`客胜赔率 ${odds.away_win}`}>
              <Tag color={parseFloat(String(odds.away_win)) < 2 ? 'red' : 'default'}>
                客{odds.away_win}
              </Tag>
            </Tooltip>
          </Space>
        )
      },
    },
    {
      title: '让球胜平负',
      key: 'handicap_odds',
      width: 200,
      render: (_: unknown, r: PredictionItem) => {
        const odds = r.odds
        if (!odds || !odds.handicap_home_win) {
          return <span style={{ color: '#ccc' }}>-</span>
        }
        return (
          <Space direction="vertical" size={2} style={{ fontSize: 11 }}>
            <div>
              <Tag style={{ fontSize: 10 }}>{odds.handicap || '让球'}</Tag>
            </div>
            <Space size={2}>
              <Tooltip title={`让球主胜 ${odds.handicap_home_win}`}>
                <Tag color="blue" style={{ fontSize: 10 }}>
                  主{odds.handicap_home_win}
                </Tag>
              </Tooltip>
              <Tooltip title={`让球平局 ${odds.handicap_draw}`}>
                <Tag color="orange" style={{ fontSize: 10 }}>
                  平{odds.handicap_draw}
                </Tag>
              </Tooltip>
              <Tooltip title={`让球客胜 ${odds.handicap_away_win}`}>
                <Tag color="red" style={{ fontSize: 10 }}>
                  客{odds.handicap_away_win}
                </Tag>
              </Tooltip>
            </Space>
          </Space>
        )
      },
    },
    {
      title: '预测比分',
      dataIndex: 'predicted_score',
      width: 80,
      align: 'center' as const,
      render: (v: string) => <span style={{ fontWeight: 'bold', color: '#1890ff' }}>{v}</span>,
    },
    {
      title: '大球',
      dataIndex: 'over_2_5_prob',
      width: 70,
      align: 'center' as const,
      render: (v: number) => (
        <Tag color={v > 0.6 ? 'purple' : 'default'}>{(v * 100).toFixed(0)}%</Tag>
      ),
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      width: 100,
      render: (v: number) => (
        <Progress
          percent={Math.round(v * 100)}
          size="small"
          strokeColor={v > 0.6 ? '#52c41a' : v > 0.4 ? '#faad14' : '#ff4d4f'}
        />
      ),
    },
    {
      title: 'EV',
      dataIndex: 'ev',
      width: 80,
      render: (v: number, r: PredictionItem) => {
        if (v === undefined || v === null) return '-'
        const color = r.ev_pass ? '#52c41a' : v > 0 ? '#faad14' : '#ff4d4f'
        return (
          <Tag color={color}>
            {(v * 100).toFixed(1)}%
            {r.ev_pass && <span style={{ marginLeft: 4 }}>&#10003;</span>}
          </Tag>
        )
      },
    },
    {
      title: '预测方向',
      key: 'predicted_direction',
      width: 100,
      render: (_: unknown, r: PredictionItem) => {
        // 优先使用predicted_direction字段
        const dirMap: Record<string, string> = {
          'home': '主胜',
          'draw': '平',
          'away': '客胜'
        }
        
        // 获取预测方向
        let direction = ''
        let bgColor = '#f5f5f5'
        let textColor = '#666'
        
        if (r.predicted_direction && dirMap[r.predicted_direction]) {
          direction = dirMap[r.predicted_direction]
        } else {
          // 如果没有predicted_direction，根据概率最大确定方向
          const probs = [
            { dir: 'home', prob: r.home_win_prob, cn: '主胜' },
            { dir: 'draw', prob: r.draw_prob, cn: '平' },
            { dir: 'away', prob: r.away_win_prob, cn: '客胜' }
          ]
          const maxProb = probs.reduce((max, p) => p.prob > max.prob ? p : max, probs[0])
          direction = maxProb.cn
        }
        
        // 根据方向设置颜色
        if (direction === '主胜') {
          bgColor = '#fff1f0'
          textColor = '#f5222d'
        } else if (direction === '客胜') {
          bgColor = '#e6f7ff'
          textColor = '#1890ff'
        } else if (direction === '平') {
          bgColor = '#fff7e6'
          textColor = '#fa8c16'
        }
        
        return (
          <span style={{ 
            backgroundColor: bgColor, 
            color: textColor,
            padding: '4px 12px',
            borderRadius: 4,
            fontSize: 13,
            fontWeight: 'bold',
            display: 'inline-block'
          }}>
            {direction}
          </span>
        )
      },
    },
    {
      title: '推荐',
      key: 'recommendation',
      width: 160,
      render: (_: unknown, r: PredictionItem) => {
        const rec = r.recommendation || ''
        
        // 根据推荐文字判断星级
        const conf = r.confidence || 0
        let stars = ''
        let recType = '观望'
        
        if (rec.includes('强烈推荐') || conf >= 0.7) {
          stars = '⭐⭐⭐⭐⭐'
          recType = '强烈推荐'
        } else if (rec.includes('推荐') || conf >= 0.5) {
          stars = '⭐⭐⭐⭐'
          recType = '推荐'
        } else if (rec.includes('谨慎') || conf >= 0.3) {
          stars = '⭐⭐⭐'
          recType = '谨慎'
        } else {
          stars = '⭐⭐'
          recType = '观望'
        }
        
        // 推荐类型颜色
        let recBgColor = '#f5f5f5'
        let recTextColor = '#999'
        if (rec.includes('强烈')) {
          recBgColor = '#fff1f0'
          recTextColor = '#f5222d'
        } else if (rec.includes('推荐')) {
          recBgColor = '#e6f7ff'
          recTextColor = '#1890ff'
        } else if (rec.includes('谨慎')) {
          recBgColor = '#fff7e6'
          recTextColor = '#fa8c16'
        }
        
        return (
          <Space direction="vertical" size={0} style={{ textAlign: 'left' }}>
            <span style={{ 
              backgroundColor: recBgColor, 
              color: recTextColor,
              padding: '2px 8px',
              borderRadius: 4,
              fontSize: 11,
              display: 'inline-block'
            }}>
              {stars} {recType}
            </span>
            <span style={{ fontSize: 10, color: '#999' }}>
              {`${(r.home_win_prob * 100).toFixed(0)}%/${(r.draw_prob * 100).toFixed(0)}%/${(r.away_win_prob * 100).toFixed(0)}%`}
            </span>
          </Space>
        )
      },
    },
    {
      title: '六维分析',
      key: 'six_dimension',
      width: 200,
      render: (_: unknown, r: PredictionItem) => {
        if (!r.is_kleague || !r.six_dimension) {
          return <span style={{ color: '#ccc' }}>-</span>
        }
        const sd = r.six_dimension
        return (
          <Space direction="vertical" size={2} style={{ fontSize: 11 }}>
            <div><Tag color="blue" style={{ fontSize: 10 }}>D</Tag> {sd.direction}</div>
            <div><Tag color="green" style={{ fontSize: 10 }}>G</Tag> {sd.over_under}</div>
            <div><Tag color="orange" style={{ fontSize: 10 }}>H</Tag> {sd.handicap}</div>
            <div><Tag color="purple" style={{ fontSize: 10 }}>S</Tag> {sd.score}</div>
            <div><Tag color="cyan" style={{ fontSize: 10 }}>F</Tag> {sd.half_full_time}</div>
          </Space>
        )
      },
    },
    {
      title: '价值投注',
      dataIndex: 'value_bet',
      width: 70,
      render: (v: ValueBetResult | string | null) => {
        if (!v) return <span style={{ color: '#ccc' }}>-</span>
        const dirMap: Record<string, string> = { home: '主胜', draw: '平局', away: '客胜' }
        let direction = ''
        let tooltipText = ''
        let bestDevData: any = null
        
        if (typeof v === 'object') {
          // 优先使用 best_direction
          if (v.best_direction) {
            direction = dirMap[v.best_direction] || v.best_direction
            if (v.directions && v.directions[v.best_direction]) {
              bestDevData = v.directions[v.best_direction]
            }
          } else if (v.directions) {
            // 从 directions 找出偏差最大的方向（市场被低估）
            const dirs = v.directions
            let maxDev = -1
            for (const [key, d] of Object.entries(dirs) as [string, any][]) {
              if (d && d.deviation > 0 && d.deviation > maxDev) {
                maxDev = d.deviation
                bestDevData = d
                direction = dirMap[key] || key
              }
            }
          }
        } else {
          direction = '价值'
        }
        
        if (!direction || !bestDevData) {
          if (!direction) return <span style={{ color: '#ccc' }}>-</span>
          return <Tag color="green">{direction}</Tag>
        }
        
        // 生成 tooltip 内容
        const modelProb = (bestDevData.model_prob * 100).toFixed(1)
        const impliedProb = (bestDevData.implied_prob * 100).toFixed(1)
        const deviation = (bestDevData.deviation * 100).toFixed(1)
        const isStrongValue = bestDevData.deviation > 0.05
        const valueTag = isStrongValue ? '★ 强价值' : '☆ 弱价值'
        tooltipText = `${valueTag}\n${direction} 被市场低估\n模型概率: ${modelProb}%\n赔率隐含概率: ${impliedProb}%\n偏差: +${deviation}%\n${isStrongValue ? '偏差>5%，强烈建议投注' : '偏差<5%，谨慎参考'}`
        
        return (
          <Tooltip title={tooltipText}>
            <Tag color="green" style={{ cursor: 'pointer' }}>{direction}</Tag>
          </Tooltip>
        )
      },
    },
    {
      title: '冷门',
      dataIndex: 'cold_surprise',
      width: 70,
      render: (v: ColdSurpriseResult | string | null) => {
        if (!v) return <span style={{ color: '#ccc' }}>-</span>
        return (
          <Tag color="orange">冷门</Tag>
        )
      },
    },
    {
      title: '陷阱',
      dataIndex: 'trap_alert',
      width: 70,
      render: (v: string | null) => v ? (
        <Tooltip title={v}><Badge status="error" text={<span style={{ fontSize: 11, color: '#ff4d4f' }}>⚠️陷阱</span>} /></Tooltip>
      ) : <span style={{ color: '#ccc' }}>-</span>,
    },
    {
      title: '操作',
      key: 'action',
      width: 70,
      render: (_: unknown, r: PredictionItem) => (
        <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => navigate(`/match/${r.match_id}`)}>
          详情
        </Button>
      ),
    },
  ]

  // 统计
  const strongRec = predictions.filter(p => p.recommendation.includes('强烈')).length
  const valueBets = predictions.filter(p => !!p.value_bet).length
  const coldSurprises = predictions.filter(p => !!p.cold_surprise).length
  const trapAlerts = predictions.filter(p => p.trap_alert).length
  const kleagueMatches = predictions.filter(p => p.is_kleague).length
  const avgConf = predictions.length
    ? predictions.reduce((s, p) => s + p.confidence, 0) / predictions.length
    : 0

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <AimOutlined style={{ marginRight: 8 }} />
          预测分析
        </h2>
        <Space>
          {modelVersion && <Tag>模型: {modelVersion}</Tag>}
          <Button icon={<ReloadOutlined />} onClick={fetchPredictions} loading={loading}>刷新</Button>
          <Button type="primary" icon={<ThunderboltOutlined />} onClick={handlePredict} loading={predicting}>
            重新预测
          </Button>
        </Space>
      </div>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={4}>
          <Card size="small">
            <Statistic title="预测场次" value={predictions.length} prefix={<TrophyOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="K联赛" value={kleagueMatches} prefix={<ThunderboltOutlined />} valueStyle={{ color: '#ff4d4f' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="强烈推荐" value={strongRec} prefix={<RiseOutlined />} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="价值投注" value={valueBets} prefix={<ThunderboltOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="冷门发现" value={coldSurprises} prefix={<ExclamationCircleOutlined />} valueStyle={{ color: '#fa8c16' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="赔率陷阱" value={trapAlerts} prefix={<WarningOutlined />} valueStyle={{ color: '#ff4d4f' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="平均置信度" value={(avgConf * 100).toFixed(1)} suffix="%" valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
      </Row>

      {/* 命中率分类统计 */}
      <Card size="small" style={{ marginBottom: 16, background: '#f6ffed', borderColor: '#b7eb8f' }}>
        <Row gutter={16} align="middle">
          <Col span={24}>
            <span style={{ fontWeight: 600, color: '#52c41a' }}>
              <TrophyOutlined style={{ marginRight: 8 }} />
              历史命中率统计（按推荐级别）
            </span>
          </Col>
        </Row>
        <Row gutter={16} style={{ marginTop: 12 }}>
          <Col span={8}>
            <Card size="small" style={{ background: '#fff2f0', borderColor: '#ffccc7' }}>
              <Statistic
                title="强烈推荐命中率"
                value={accuracyStats?.strong?.hit_rate || 0}
                precision={1}
                suffix="%"
                valueStyle={{ color: '#ff4d4f', fontSize: 20 }}
              />
              <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
                {accuracyStats?.strong?.correct || 0} / {accuracyStats?.strong?.total || 0} 单
              </div>
            </Card>
          </Col>
          <Col span={8}>
            <Card size="small" style={{ background: '#f0f5ff', borderColor: '#adc6ff' }}>
              <Statistic
                title="普通推荐命中率"
                value={accuracyStats?.normal?.hit_rate || 0}
                precision={1}
                suffix="%"
                valueStyle={{ color: '#1890ff', fontSize: 20 }}
              />
              <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
                {accuracyStats?.normal?.correct || 0} / {accuracyStats?.normal?.total || 0} 单
              </div>
            </Card>
          </Col>
          <Col span={8}>
            <Card size="small" style={{ background: '#f9f0ff', borderColor: '#d3adf7' }}>
              <Statistic
                title="发现命中率"
                value={accuracyStats?.discovery?.hit_rate || 0}
                precision={1}
                suffix="%"
                valueStyle={{ color: '#722ed1', fontSize: 20 }}
              />
              <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
                {accuracyStats?.discovery?.correct || 0} / {accuracyStats?.discovery?.total || 0} 单
              </div>
            </Card>
          </Col>
        </Row>
      </Card>

      {/* 预测结果表格 - 按轮次分组 */}
      <Card>
        <Tabs defaultActiveKey="predictions" items={[
          {
            key: 'predictions',
            label: '预测列表',
            children: (
              <>
                {roundGroups.length === 0 ? (
                  <div style={{ textAlign: 'center', color: '#999', padding: 40 }}>
                    暂无预测数据
                  </div>
                ) : (
                  roundGroups.map(group => (
                    <div key={`${group.period}_${group.round_name}`} style={{ marginBottom: 20 }}>
                      {/* 轮次分组头部 */}
                      <div style={{ 
                        background: 'linear-gradient(90deg, #1890ff 0%, #70b8ff 100%)',
                        color: 'white',
                        padding: '10px 14px',
                        borderRadius: 6,
                        marginBottom: 10,
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        boxShadow: '0 2px 8px rgba(24,144,255,0.3)'
                      }}>
                        <span style={{ fontSize: 15, fontWeight: 600 }}>
                          {group.period}期 {group.round_name} 共{group.count}场比赛
                        </span>
                        <Tag style={{ background: 'rgba(255,255,255,0.2)', border: 'none', color: 'white' }}>
                          {group.round_name}
                        </Tag>
                      </div>
                      <Table
                        columns={columns}
                        dataSource={group.matches}
                        rowKey="match_id"
                        loading={loading}
                        pagination={false}
                        size="small"
                      />
                    </div>
                  ))
                )}
              </>
            ),
          },
          {
            key: 'rules',
            label: '计算规则',
            children: <PredictionRules />,
          },
        ]} />
      </Card>

      {/* 模型说明 */}
      <Card title="模型说明" size="small" style={{ marginTop: 16 }}>
        <Descriptions size="small" column={2}>
          <Descriptions.Item label="模型版本">{modelVersion || 'v3.0.0-three-source'}</Descriptions.Item>
          <Descriptions.Item label="预测方法">三源融合（Elo + 市场赔率 + 泊松分布）</Descriptions.Item>
          <Descriptions.Item label="因子构成">
            Elo权重 {((modelVersion?.includes('v3') || modelVersion?.includes('three')) ? '30%' : '30%')}
            + 市场权重 {((modelVersion?.includes('v3') || modelVersion?.includes('three')) ? '45%' : '35%')}
            + 泊松权重 {((modelVersion?.includes('v3') || modelVersion?.includes('three')) ? '25%' : '15%')}
            + 近况/交锋/伤停修正
          </Descriptions.Item>
          <Descriptions.Item label="比分预测">泊松分布 + 场均进失球</Descriptions.Item>
          <Descriptions.Item label="价值投注">模型概率与赔率隐含概率偏差 &gt; 5%</Descriptions.Item>
          <Descriptions.Item label="冷门发现">9因子评分系统，阈值≥5.0</Descriptions.Item>
          <Descriptions.Item label="置信度">概率 × (1 + max(0, EV))</Descriptions.Item>
          <Descriptions.Item label="EV门禁">置信度≥40% 且 0% &lt; EV &lt; 25%</Descriptions.Item>
          <Descriptions.Item label="EV公式">EV = 概率 × 赔率 - 1</Descriptions.Item>
        </Descriptions>
      </Card>
    </div>
  )
}
