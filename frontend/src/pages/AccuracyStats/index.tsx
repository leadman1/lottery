/**
 * 命中率统计页面
 */
import { useState, useEffect } from 'react'
import {
  Card, Row, Col, Statistic, Table, Tag, Space, Button, Progress, Tooltip, Popconfirm, message,
} from 'antd'
import {
  TrophyOutlined, RiseOutlined, ThunderboltOutlined, ReloadOutlined,
  CheckCircleOutlined, CloseCircleOutlined, HistoryOutlined, EditOutlined,
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'
import PredictionRules from '../Prediction/components/PredictionRules'

const api = axios.create({ baseURL: '/api' })

interface RecStats {
  level: string
  name: string
  total: number
  correct: number
  hit_rate: number
  color?: string
  icon?: string
}

interface ConfidenceStats {
  A: RecStats
  B: RecStats
  C: RecStats
  strong: RecStats
  normal: RecStats
  '5star'?: RecStats
  '4star'?: RecStats
  '3star'?: RecStats
  watch?: RecStats
}

interface ValueStats {
  value_bets: {
    total: number
    won: number
    lost: number
    hit_rate: number
    stake: number
    avg_odds: number
    min_odds: number
    max_odds: number
  }
  normal_bets: {
    total: number
    won: number
    hit_rate: number
    stake: number
  }
}

interface PredictionRecord {
  id: number
  match_id: number
  recommendation: string
  predicted_direction: string  // 预测赛果：home_win/draw/away_win
  confidence: number | null
  is_correct: boolean | null
  home_team: string
  away_team: string
  home_score: number | null
  away_score: number | null
  predicted_home: number
  predicted_away: number
  odds: number
  odds_home: number | null
  odds_draw: number | null
  odds_away: number | null
  handicap_home: number | null
  handicap_draw: number | null
  handicap_away: number | null
  handicap: number | null
  prob: number
  ev: number
  is_discovery: boolean
  discovery_direction: string | null
  discovery_ev: number | null
  discovery_odds: number | null
  discovery_prob: number | null
  discovery_correct: boolean | null
  match_date: string
  created_at: string
  league?: string
  home_win_prob: number  // 主胜概率
  away_win_prob: number  // 客胜概率
  draw_prob: number  // 平局概率
}

export default function AccuracyStats() {
  const [recStats, setRecStats] = useState<RecStats[]>([])
  const [confidenceStats, setConfidenceStats] = useState<ConfidenceStats | null>(null)
  const [valueStats, setValueStats] = useState<ValueStats | null>(null)
  const [recentRecords, setRecentRecords] = useState<PredictionRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [statsLoading, setStatsLoading] = useState(false)

  // 加载推荐级别和置信度等级统计
  const loadRecStats = async () => {
    setStatsLoading(true)
    try {
      // 使用新的按置信度等级API，同时返回推荐级别和置信度等级统计
      const res = await api.get('/predictions/accuracy/by-confidence-level')
      const data = res.data
      
      // 保存置信度等级统计
      setConfidenceStats(data)
      
      // 转换为数组格式显示推荐级别统计（只显示有数据的级别，按优先级排序）
      const statsArray: RecStats[] = []
      const recOrder = ['5star', '4star', '3star', 'watch']
      for (const level of recOrder) {
        if (data[level] && data[level].total > 0) {
          statsArray.push(data[level])
        }
      }
      setRecStats(statsArray)
    } catch (err) {
      console.error('加载统计失败:', err)
    } finally {
      setStatsLoading(false)
    }
  }

  // 加载价值投注统计
  const loadValueStats = async () => {
    try {
      const res = await api.get('/bet-slips/statistics/value-bets')
      // 直接使用返回数据
      setValueStats(res.data.data || res.data)
    } catch (err) {
      console.error('加载价值投注统计失败:', err)
    }
  }

  // 加载最近预测记录
  const loadRecentRecords = async () => {
    setLoading(true)
    try {
      const res = await api.get('/predictions/recent?limit=200')
      // 直接使用返回数据
      setRecentRecords(res.data.data || res.data || [])
    } catch (err) {
      console.error('加载最近记录失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRecStats()
    loadValueStats()
    loadRecentRecords()
  }, [])

  // 矫正发现命中状态
  const correctDiscovery = async (predictionId: number, correct: boolean) => {
    try {
      await api.put(`/predictions/${predictionId}/discovery-correct`, null, { params: { correct } })
      message.success(`已矫正为「${correct ? '命中' : '未中'}」`)
      loadRecentRecords()
      loadValueStats()
    } catch {
      message.error('矫正失败')
    }
  }

  // 计算总命中率
  const totalStats = recStats.reduce(
    (acc, r) => ({
      total: acc.total + r.total,
      correct: acc.correct + r.correct,
    }),
    { total: 0, correct: 0 }
  )
  const overallHitRate = totalStats.total > 0 ? (totalStats.correct / totalStats.total) * 100 : 0

  // 推荐级别列
  const recColumns = [
    {
      title: '推荐级别',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record: RecStats) => {
        // 根据level确定颜色和图标
        let color = record.color || 'default'
        let icon = null
        if (record.level === '5star') {
          icon = <span style={{ color: '#f5222d' }}>⭐⭐⭐⭐⭐</span>
        } else if (record.level === '4star') {
          icon = <span style={{ color: '#fa8c16' }}>⭐⭐⭐⭐</span>
        } else if (record.level === '3star') {
          icon = <span style={{ color: '#1890ff' }}>⭐⭐⭐</span>
        } else if (record.level === 'strong') {
          icon = <ThunderboltOutlined />
          color = '#722ed1'
        } else if (record.level === 'watch') {
          icon = <span style={{ color: '#999' }}>👁</span>
          color = '#999'
        } else {
          icon = <TrophyOutlined />
          color = '#52c41a'
        }
        return <Tag color={color} icon={icon}>{name}</Tag>
      },
    },
    {
      title: '预测总数',
      dataIndex: 'total',
      key: 'total',
      sorter: (a: RecStats, b: RecStats) => a.total - b.total,
    },
    {
      title: '命中数',
      dataIndex: 'correct',
      key: 'correct',
      render: (c: number) => <span style={{ color: '#52c41a' }}>{c}</span>,
    },
    {
      title: '命中率',
      dataIndex: 'hit_rate',
      key: 'hit_rate',
      sorter: (a: RecStats, b: RecStats) => a.hit_rate - b.hit_rate,
      render: (rate: number) => (
        <span>
          <Progress
            percent={rate}
            size="small"
            format={(p) => `${p?.toFixed(1)}%`}
            strokeColor={rate >= 50 ? '#52c41a' : rate >= 40 ? '#faad14' : '#ff4d4f'}
          />
        </span>
      ),
    },
  ]

  // 最近记录列
  const recordColumns = [
    {
      title: '序号',
      key: 'index',
      width: 60,
      render: (_: any, r: PredictionRecord, idx: number) => idx + 1,
    },
    {
      title: '日期',
      dataIndex: 'match_date',
      key: 'match_date',
      width: 100,
      render: (d: string) => dayjs(d).format('MM-DD'),
    },
    {
      title: '比赛',
      key: 'match',
      render: (_: any, r: PredictionRecord) => (
        <span>
          {r.home_team} vs {r.away_team}
        </span>
      ),
    },
    {
      title: '预测',
      key: 'prediction',
      width: 160,
      render: (_: any, r: PredictionRecord) => {
        // 使用数据库中存储的预测方向
        const directionMap: Record<string, { text: string; bgColor: string; textColor: string }> = {
          'home_win': { text: '主胜', bgColor: '#fff1f0', textColor: '#f5222d' },
          'home': { text: '主胜', bgColor: '#fff1f0', textColor: '#f5222d' },
          'draw': { text: '平', bgColor: '#fff7e6', textColor: '#fa8c16' },
          'away_win': { text: '客胜', bgColor: '#e6f7ff', textColor: '#1890ff' },
          'away': { text: '客胜', bgColor: '#e6f7ff', textColor: '#1890ff' },
        }
        
        const dirInfo = directionMap[r.predicted_direction] || { text: '未知', bgColor: '#f5f5f5', textColor: '#666' }
        
        // 根据置信度显示星级
        const conf = r.confidence || 0
        let stars = ''
        if (conf >= 0.7) {
          stars = '⭐⭐⭐⭐⭐'
        } else if (conf >= 0.5) {
          stars = '⭐⭐⭐⭐'
        } else if (conf >= 0.3) {
          stars = '⭐⭐⭐'
        }
        
        return (
          <Space direction="vertical" size={0}>
            <span style={{ 
              backgroundColor: dirInfo.bgColor, 
              color: dirInfo.textColor,
              padding: '2px 8px',
              borderRadius: 4,
              fontSize: 12,
              fontWeight: 'bold',
              display: 'inline-block'
            }}>
              {stars} {dirInfo.text}
            </span>
            <span style={{ fontSize: 10, color: '#999' }}>
              {conf >= 0.3 ? `${(r.home_win_prob * 100).toFixed(0)}% / ${(r.draw_prob * 100).toFixed(0)}% / ${(r.away_win_prob * 100).toFixed(0)}%` : ''}
            </span>
          </Space>
        )
      },
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      key: 'confidence',
      width: 80,
      render: (conf: number | null) => {
        if (conf === null || conf === undefined) return <span style={{ color: '#999' }}>-</span>
        const percent = (conf * 100).toFixed(0)
        // 根据置信度等级显示颜色
        let color = '#999'
        if (conf >= 0.7) color = '#f5222d'  // A级
        else if (conf >= 0.5) color = '#fa8c16'  // B级
        else color = '#52c41a'  // C级
        return (
          <span style={{ color, fontWeight: 'bold' }}>{percent}%</span>
        )
      },
    },
    {
      title: '胜平负赔率',
      key: 'odds_full',
      width: 130,
      render: (_: any, r: PredictionRecord) => {
        if (!r.odds_home && !r.odds_draw && !r.odds_away) return <span style={{ color: '#999' }}>-</span>
        return (
          <span style={{ fontSize: 11 }}>
            <span style={{ color: '#f5222d' }}>{r.odds_home?.toFixed(2) || '-'}</span>
            {' / '}
            <span style={{ color: '#faad14' }}>{r.odds_draw?.toFixed(2) || '-'}</span>
            {' / '}
            <span style={{ color: '#1890ff' }}>{r.odds_away?.toFixed(2) || '-'}</span>
          </span>
        )
      },
    },
    {
      title: '让球赔率',
      key: 'odds_handicap',
      width: 140,
      render: (_: any, r: PredictionRecord) => {
        if (!r.handicap_home && !r.handicap_draw && !r.handicap_away) return <span style={{ color: '#999' }}>-</span>
        return (
          <span style={{ fontSize: 11 }}>
            {r.handicap != null && <span style={{ color: '#722ed1', marginRight: 3 }}>({r.handicap > 0 ? '+' : ''}{r.handicap})</span>}
            <span style={{ color: '#f5222d' }}>{r.handicap_home?.toFixed(2) || '-'}</span>
            {' / '}
            <span style={{ color: '#faad14' }}>{r.handicap_draw?.toFixed(2) || '-'}</span>
            {' / '}
            <span style={{ color: '#1890ff' }}>{r.handicap_away?.toFixed(2) || '-'}</span>
          </span>
        )
      },
    },
    {
      title: '预测比分',
      key: 'predicted',
      width: 90,
      render: (_: any, r: PredictionRecord) => (
        <span>{r.predicted_home.toFixed(1)} - {r.predicted_away.toFixed(1)}</span>
      ),
    },
    {
      title: '实际比分',
      key: 'score',
      width: 80,
      render: (_: any, r: PredictionRecord) => {
        if (r.home_score === null) return <Tag>未赛</Tag>
        return <span style={{ fontWeight: 'bold' }}>{r.home_score}:{r.away_score}</span>
      },
    },
    {
      title: '实际赛果',
      key: 'actual_result',
      width: 70,
      render: (_: any, r: PredictionRecord) => {
        if (r.home_score === null) return <Tag>未赛</Tag>
        let result: string
        let color: string
        const awayScore = r.away_score ?? 0
        if (r.home_score > awayScore) {
          result = '主胜'
          color = '#f5222d'
        } else if (r.home_score < awayScore) {
          result = '客胜'
          color = '#1890ff'
        } else {
          result = '平'
          color = '#faad14'
        }
        return <span style={{ fontWeight: 'bold', color }}>{result}</span>
      },
    },
    {
      title: '命中情况',
      dataIndex: 'is_correct',
      key: 'is_correct',
      width: 70,
      render: (correct: boolean | null) => {
        if (correct === null) return <Tag>待定</Tag>
        return correct ? (
          <Tag color="success" icon={<CheckCircleOutlined />}>命中</Tag>
        ) : (
          <Tag color="error" icon={<CloseCircleOutlined />}>未中</Tag>
        )
      },
    },
    {
      title: '发现',
      dataIndex: 'is_discovery',
      key: 'is_discovery',
      width: 60,
      render: (isDiscovery: boolean) => {
        if (!isDiscovery) return <span style={{ color: '#999' }}>-</span>
        return <Tag color="purple">是</Tag>
      },
    },
    {
      title: '发现详情',
      key: 'discovery_detail',
      width: 150,
      render: (_: any, r: PredictionRecord) => {
        if (!r.is_discovery || !r.discovery_direction) {
          return <span style={{ color: '#999' }}>-</span>
        }
        // 转换方向为中文
        const directionMap: Record<string, string> = {
          'home_win': '主胜',
          'draw': '平局',
          'away_win': '客胜',
        }
        const directionText = directionMap[r.discovery_direction] || r.discovery_direction
        const discEv = r.discovery_ev || 0
        const discProb = r.discovery_prob || 0
        const discOdds = r.discovery_odds || 0
        return (
          <Tooltip title={`模型概率: ${(discProb * 100).toFixed(1)}%, 隐含概率: ${discOdds ? (100 / discOdds).toFixed(1) : 0}%, 偏差: +${(discEv * 100).toFixed(1)}%`}>
            <span style={{ color: '#722ed1', fontWeight: 500 }}>
              {directionText} 偏差=+{(discEv * 100).toFixed(1)}%
            </span>
          </Tooltip>
        )
      },
    },
    {
      title: '发现命中',
      key: 'discovery_result',
      width: 130,
      render: (_: any, r: PredictionRecord) => {
        if (!r.is_discovery) return <span style={{ color: '#999' }}>-</span>
        const newValue = !(r.discovery_correct ?? false)
        return (
          <Space size={4}>
            {r.discovery_correct === null ? <Tag>待定</Tag> :
              r.discovery_correct ? (
                <Tag color="success" icon={<CheckCircleOutlined />}>命中</Tag>
              ) : (
                <Tag color="error" icon={<CloseCircleOutlined />}>未中</Tag>
              )
            }
            <Popconfirm
              title={`确定将发现命中矫正为「${newValue ? '命中' : '未中'}」吗？`}
              onConfirm={() => correctDiscovery(r.id, newValue)}
            >
              <Button type="link" size="small" icon={<EditOutlined />} style={{ fontSize: 11, padding: 0 }}>矫正</Button>
            </Popconfirm>
          </Space>
        )
      },
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <h2><RiseOutlined /> 命中率统计</h2>
        <Button
          icon={<ReloadOutlined />}
          onClick={() => { loadRecStats(); loadValueStats(); loadRecentRecords(); }}
        >
          刷新数据
        </Button>
      </Space>

      {/* 总体统计 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="总预测数"
              value={totalStats.total}
              prefix={<TrophyOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="总命中数"
              value={totalStats.correct}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="综合命中率"
              value={overallHitRate}
              precision={1}
              suffix="%"
              prefix={<RiseOutlined />}
              valueStyle={{ color: overallHitRate >= 50 ? '#52c41a' : overallHitRate >= 40 ? '#faad14' : '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="价值投注数"
              value={valueStats?.value_bets?.total || 0}
              prefix={<ThunderboltOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 计算发现命中率 */}
      {(() => {
        const discoveryRecords = recentRecords.filter(r => r.is_discovery)
        const discoveryTotal = discoveryRecords.length
        // 发现命中 = 实际结果与发现方向一致
        const discoveryCorrect = discoveryRecords.filter(r => r.discovery_correct === true).length
        const discoveryRate = discoveryTotal > 0 ? (discoveryCorrect / discoveryTotal) * 100 : 0
        return (
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="发现投注数"
                  value={discoveryTotal}
                  prefix={<ThunderboltOutlined />}
                  valueStyle={{ color: '#722ed1' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="发现命中数"
                  value={discoveryCorrect}
                  prefix={<CheckCircleOutlined />}
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
            <Col span={12}>
              <Card>
                <Statistic
                  title="发现命中率"
                  value={discoveryRate}
                  precision={1}
                  suffix="%"
                  prefix={<ThunderboltOutlined />}
                  valueStyle={{ color: discoveryRate >= 50 ? '#52c41a' : discoveryRate >= 40 ? '#faad14' : '#ff4d4f' }}
                />
                {discoveryTotal > 0 && (
                  <Progress
                    percent={discoveryRate}
                    size="small"
                    style={{ marginTop: 8 }}
                    strokeColor={discoveryRate >= 50 ? '#52c41a' : discoveryRate >= 40 ? '#faad14' : '#ff4d4f'}
                  />
                )}
              </Card>
            </Col>
          </Row>
        )
      })()}

      {/* 按置信度等级统计 */}
      {confidenceStats && (
        <Card
          title={<><ThunderboltOutlined /> 按置信度等级统计</>}
          loading={statsLoading}
          style={{ marginBottom: 16, background: 'linear-gradient(135deg, #f8f8f8 0%, #fff 100%)' }}
        >
          <Row gutter={16}>
            {/* A级: 强置信 >= 70% */}
            <Col span={8}>
              <Card
                size="small"
                title={
                  <span>
                    <span style={{ fontSize: 18, marginRight: 8 }}>🔥</span>
                    A级(强置信≥70%)
                  </span>
                }
                style={{ borderColor: '#f5222d', borderWidth: 2 }}
              >
                <Statistic
                  title="命中率"
                  value={confidenceStats.A?.hit_rate || 0}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: (confidenceStats.A?.hit_rate || 0) >= 50 ? '#52c41a' : '#ff4d4f', fontSize: 28 }}
                />
                <Progress
                  percent={confidenceStats.A?.hit_rate || 0}
                  size="small"
                  style={{ marginTop: 12 }}
                  strokeColor={(confidenceStats.A?.hit_rate || 0) >= 50 ? '#52c41a' : '#ff4d4f'}
                />
                <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                  <div>预测数: <strong>{confidenceStats.A?.total || 0}</strong></div>
                  <div>命中数: <strong style={{ color: '#52c41a' }}>{confidenceStats.A?.correct || 0}</strong></div>
                </div>
              </Card>
            </Col>
            {/* B级: 中置信 50-70% */}
            <Col span={8}>
              <Card
                size="small"
                title={
                  <span>
                    <span style={{ fontSize: 18, marginRight: 8 }}>⚡</span>
                    B级(中置信50-70%)
                  </span>
                }
                style={{ borderColor: '#fa8c16', borderWidth: 2 }}
              >
                <Statistic
                  title="命中率"
                  value={confidenceStats.B?.hit_rate || 0}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: (confidenceStats.B?.hit_rate || 0) >= 50 ? '#52c41a' : '#fa8c16', fontSize: 28 }}
                />
                <Progress
                  percent={confidenceStats.B?.hit_rate || 0}
                  size="small"
                  style={{ marginTop: 12 }}
                  strokeColor={(confidenceStats.B?.hit_rate || 0) >= 50 ? '#52c41a' : '#fa8c16'}
                />
                <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                  <div>预测数: <strong>{confidenceStats.B?.total || 0}</strong></div>
                  <div>命中数: <strong style={{ color: '#52c41a' }}>{confidenceStats.B?.correct || 0}</strong></div>
                </div>
              </Card>
            </Col>
            {/* C级: 低置信 < 50% */}
            <Col span={8}>
              <Card
                size="small"
                title={
                  <span>
                    <span style={{ fontSize: 18, marginRight: 8 }}>🌱</span>
                    C级(低置信&lt;50%)
                  </span>
                }
                style={{ borderColor: '#52c41a', borderWidth: 2 }}
              >
                <Statistic
                  title="命中率"
                  value={confidenceStats.C?.hit_rate || 0}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: (confidenceStats.C?.hit_rate || 0) >= 40 ? '#52c41a' : '#999', fontSize: 28 }}
                />
                <Progress
                  percent={confidenceStats.C?.hit_rate || 0}
                  size="small"
                  style={{ marginTop: 12 }}
                  strokeColor={(confidenceStats.C?.hit_rate || 0) >= 40 ? '#52c41a' : '#999'}
                />
                <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                  <div>预测数: <strong>{confidenceStats.C?.total || 0}</strong></div>
                  <div>命中数: <strong style={{ color: '#52c41a' }}>{confidenceStats.C?.correct || 0}</strong></div>
                </div>
              </Card>
            </Col>
          </Row>
          {/* 置信度等级说明 */}
          <div style={{ marginTop: 16, padding: '12px 16px', background: '#f5f5f5', borderRadius: 8, fontSize: 12, color: '#666' }}>
            <strong>置信度等级说明：</strong>
            <ul style={{ margin: '8px 0 0 0', paddingLeft: 20 }}>
              <li>🔥 <strong>A级(强置信)</strong>：置信度≥70%，模型对预测结果最有把握</li>
              <li>⚡ <strong>B级(中置信)</strong>：置信度50%-70%，模型有一定把握</li>
              <li>🌱 <strong>C级(低置信)</strong>：置信度&lt;50%，模型把握较低，建议谨慎投注</li>
            </ul>
          </div>
        </Card>
      )}

      {/* 按推荐级别统计 - 卡片式显示 */}
      {confidenceStats && (
        <Card
          title={<><TrophyOutlined /> 按推荐级别统计</>}
          loading={statsLoading}
          style={{ marginBottom: 16, background: 'linear-gradient(135deg, #fafafa 0%, #fff 100%)' }}
        >
          <Row gutter={16}>
            {/* 五星级 */}
            {confidenceStats['5star'] && confidenceStats['5star'].total > 0 && (
              <Col span={8}>
                <Card
                  size="small"
                  title={
                    <span>
                      <span style={{ color: '#f5222d', fontSize: 16 }}>⭐⭐⭐⭐⭐</span>
                      <span style={{ marginLeft: 8 }}>五星级</span>
                    </span>
                  }
                  style={{ borderColor: '#f5222d', borderWidth: 2 }}
                >
                  <Statistic
                    title="命中率"
                    value={confidenceStats['5star']?.hit_rate || 0}
                    precision={1}
                    suffix="%"
                    valueStyle={{ color: (confidenceStats['5star']?.hit_rate || 0) >= 50 ? '#52c41a' : '#ff4d4f', fontSize: 24 }}
                  />
                  <Progress
                    percent={confidenceStats['5star']?.hit_rate || 0}
                    size="small"
                    style={{ marginTop: 8 }}
                    strokeColor={(confidenceStats['5star']?.hit_rate || 0) >= 50 ? '#52c41a' : '#ff4d4f'}
                  />
                  <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                    预测数: {confidenceStats['5star']?.total || 0} | 命中: {confidenceStats['5star']?.correct || 0}
                  </div>
                </Card>
              </Col>
            )}
            {/* 四星级 */}
            {confidenceStats['4star'] && confidenceStats['4star'].total > 0 && (
              <Col span={8}>
                <Card
                  size="small"
                  title={
                    <span>
                      <span style={{ color: '#fa8c16', fontSize: 16 }}>⭐⭐⭐⭐</span>
                      <span style={{ marginLeft: 8 }}>四星级</span>
                    </span>
                  }
                  style={{ borderColor: '#fa8c16', borderWidth: 2 }}
                >
                  <Statistic
                    title="命中率"
                    value={confidenceStats['4star']?.hit_rate || 0}
                    precision={1}
                    suffix="%"
                    valueStyle={{ color: (confidenceStats['4star']?.hit_rate || 0) >= 50 ? '#52c41a' : '#fa8c16', fontSize: 24 }}
                  />
                  <Progress
                    percent={confidenceStats['4star']?.hit_rate || 0}
                    size="small"
                    style={{ marginTop: 8 }}
                    strokeColor={(confidenceStats['4star']?.hit_rate || 0) >= 50 ? '#52c41a' : '#fa8c16'}
                  />
                  <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                    预测数: {confidenceStats['4star']?.total || 0} | 命中: {confidenceStats['4star']?.correct || 0}
                  </div>
                </Card>
              </Col>
            )}
            {/* 三星级 */}
            {confidenceStats['3star'] && confidenceStats['3star'].total > 0 && (
              <Col span={8}>
                <Card
                  size="small"
                  title={
                    <span>
                      <span style={{ color: '#1890ff', fontSize: 16 }}>⭐⭐⭐</span>
                      <span style={{ marginLeft: 8 }}>三星级</span>
                    </span>
                  }
                  style={{ borderColor: '#1890ff', borderWidth: 2 }}
                >
                  <Statistic
                    title="命中率"
                    value={confidenceStats['3star']?.hit_rate || 0}
                    precision={1}
                    suffix="%"
                    valueStyle={{ color: (confidenceStats['3star']?.hit_rate || 0) >= 50 ? '#52c41a' : '#1890ff', fontSize: 24 }}
                  />
                  <Progress
                    percent={confidenceStats['3star']?.hit_rate || 0}
                    size="small"
                    style={{ marginTop: 8 }}
                    strokeColor={(confidenceStats['3star']?.hit_rate || 0) >= 50 ? '#52c41a' : '#1890ff'}
                  />
                  <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                    预测数: {confidenceStats['3star']?.total || 0} | 命中: {confidenceStats['3star']?.correct || 0}
                  </div>
                </Card>
              </Col>
            )}
            {/* 观望 */}
            {confidenceStats['watch'] && confidenceStats['watch'].total > 0 && (
              <Col span={8}>
                <Card
                  size="small"
                  title={
                    <span>
                      <span style={{ color: '#999' }}>👁</span>
                      <span style={{ marginLeft: 8 }}>观望</span>
                    </span>
                  }
                  style={{ borderColor: '#999', borderWidth: 2 }}
                >
                  <Statistic
                    title="命中率"
                    value={confidenceStats['watch']?.hit_rate || 0}
                    precision={1}
                    suffix="%"
                    valueStyle={{ color: '#999', fontSize: 24 }}
                  />
                  <Progress
                    percent={confidenceStats['watch']?.hit_rate || 0}
                    size="small"
                    style={{ marginTop: 8 }}
                    strokeColor="#999"
                  />
                  <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                    预测数: {confidenceStats['watch']?.total || 0} | 命中: {confidenceStats['watch']?.correct || 0}
                  </div>
                </Card>
              </Col>
            )}
          </Row>
          {/* 推荐级别规则说明 */}
          <div style={{ marginTop: 16, padding: '12px 16px', background: 'linear-gradient(135deg, #fff8e1 0%, #fff 100%)', borderRadius: 8, fontSize: 12, color: '#666', border: '1px solid #ffe58f' }}>
            <strong>⭐ 推荐级别规则（基于多模型一致数量）：</strong>
            <ul style={{ margin: '8px 0 0 0', paddingLeft: 20 }}>
              <li><span style={{ color: '#f5222d' }}>⭐⭐⭐⭐⭐五星级</span>：4/4模型一致 → 最高置信度</li>
              <li><span style={{ color: '#fa8c16' }}>⭐⭐⭐⭐四星级</span>：3/4模型一致 → 高置信度</li>
              <li><span style={{ color: '#1890ff' }}>⭐⭐⭐三星级</span>：2/4模型一致 → 中置信度</li>
              <li><span style={{ color: '#999' }}>👁观望</span>：低于2个模型一致或置信度不足 → 不推荐投注</li>
            </ul>
          </div>
        </Card>
      )}

      {/* 价值投注专项统计 */}
      {valueStats && valueStats.value_bets.total > 0 && (
        <Card
          title={<><ThunderboltOutlined /> 价值投注专项统计</>}
          style={{ marginBottom: 16 }}
        >
          <Row gutter={16}>
            <Col span={8}>
              <Card title="价值投注">
                <Statistic
                  title="命中率"
                  value={valueStats.value_bets.hit_rate}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: valueStats.value_bets.hit_rate >= 50 ? '#52c41a' : '#ff4d4f' }}
                />
                <div style={{ marginTop: 16 }}>
                  <p>总投注: {valueStats.value_bets.total} 场</p>
                  <p>命中: {valueStats.value_bets.won} 场</p>
                  <p>未中: {valueStats.value_bets.lost} 场</p>
                </div>
              </Card>
            </Col>
            <Col span={8}>
              <Card title="投注金额">
                <Statistic
                  title="总投注"
                  value={valueStats.value_bets.stake}
                  precision={2}
                  suffix="元"
                />
                <div style={{ marginTop: 16 }}>
                  <p>平均赔率: {valueStats.value_bets.avg_odds.toFixed(2)}</p>
                  <p>最低赔率: {valueStats.value_bets.min_odds.toFixed(2)}</p>
                  <p>最高赔率: {valueStats.value_bets.max_odds.toFixed(2)}</p>
                </div>
              </Card>
            </Col>
            <Col span={8}>
              <Card title="普通投注">
                <Statistic
                  title="命中率"
                  value={valueStats.normal_bets.hit_rate}
                  precision={1}
                  suffix="%"
                  valueStyle={{ color: valueStats.normal_bets.hit_rate >= 50 ? '#52c41a' : '#ff4d4f' }}
                />
                <div style={{ marginTop: 16 }}>
                  <p>总投注: {valueStats.normal_bets.total} 场</p>
                  <p>命中: {valueStats.normal_bets.won} 场</p>
                </div>
              </Card>
            </Col>
          </Row>
        </Card>
      )}

      {/* 最近预测记录 */}
      <Card
        title={<><HistoryOutlined /> 最近预测记录</>}
        loading={loading}
      >
        <Table
          columns={recordColumns}
          dataSource={recentRecords}
          rowKey="id"
          pagination={{ pageSize: 20, showSizeChanger: true, pageSizeOptions: ['20', '50', '100'] }}
          size="small"
        />
      </Card>

      {/* 预测计算规则 */}
      <Card title="预测计算规则" style={{ marginTop: 16 }}>
        <PredictionRules />
      </Card>
    </div>
  )
}
