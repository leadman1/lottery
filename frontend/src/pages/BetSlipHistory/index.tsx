import { useState, useEffect } from 'react'
import {
  Card, Table, Tag, Space, Button, Statistic, Row, Col, Empty, Popconfirm, message
} from 'antd'
import {
  HistoryOutlined, CheckCircleOutlined, CloseCircleOutlined,
  DeleteOutlined, ReloadOutlined, ThunderboltOutlined
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'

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
}

interface BetSlip {
  id: number
  name: string
  stake: number
  status: string
  selections_count: number
  total_odds: number | null
  potential_win: number | null
  notes: string | null
  selections: Selection[]
  created_at: string
}

const betTypeLabels: Record<string, string> = {
  home_win: '主胜',
  draw: '平',
  away_win: '客胜',
  handicap_home_win: '让主胜',
  handicap_draw: '让球平',
  handicap_away_win: '让客胜',
}

const betTypeColors: Record<string, string> = {
  home_win: 'red',
  draw: 'orange',
  away_win: 'blue',
  handicap_home_win: 'red',
  handicap_draw: 'orange',
  handicap_away_win: 'blue',
}

const statusLabels: Record<string, { color: string; text: string }> = {
  pending: { color: 'blue', text: '待投注' },
  placed: { color: 'orange', text: '已投注' },
  won: { color: 'green', text: '中奖' },
  lost: { color: 'red', text: '未中' },
}

export default function BetSlipHistory() {
  const [slips, setSlips] = useState<BetSlip[]>([])
  const [loading, setLoading] = useState(false)
  const [expandedRows, setExpandedRows] = useState<number[]>([])
  const [stats, setStats] = useState<{
    total_bets: number
    won_count: number
    lost_count: number
    pending_count: number
    total_stake: number
    total_win_amount: number
    profit: number
    hit_rate: number
    ev: number
    roi: number
  } | null>(null)
  const [valueStats, setValueStats] = useState<{
    value_bets: { total: number, won: number, lost: number, hit_rate: number, stake: number, avg_odds: number, min_odds: number, max_odds: number }
    normal_bets: { total: number, won: number, hit_rate: number, stake: number }
  } | null>(null)

  const loadSlips = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/bet-slips')
      setSlips(data || [])
    } catch {
      message.error('加载失败')
    } finally {
      setLoading(false)
    }
  }

  const loadStats = async () => {
    try {
      const { data } = await api.get('/bet-slips/statistics/summary')
      setStats(data)
    } catch {
      // ignore
    }
    try {
      const { data } = await api.get('/bet-slips/statistics/value-bets')
      setValueStats(data)
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    loadSlips()
    loadStats()
  }, [])

  // 刷新时同时更新统计
  const handleRefresh = () => {
    loadSlips()
    loadStats()
  }

  // 更新状态
  const updateStatus = async (slipId: number, status: string) => {
    try {
      await api.put(`/bet-slips/${slipId}`, { status })
      message.success('状态已更新')
      loadSlips()
    } catch {
      message.error('更新失败')
    }
  }

  // 删除记录
  const deleteSlip = async (slipId: number) => {
    try {
      await api.delete(`/bet-slips/${slipId}`)
      message.success('已删除')
      loadSlips()
    } catch {
      message.error('删除失败')
    }
  }

  // 统计
  const totalStaked = stats?.total_stake || slips.reduce((sum, s) => sum + s.stake, 0)
  const totalWon = stats?.won_count || slips.filter(s => s.status === 'won').length
  const totalLost = stats?.lost_count || slips.filter(s => s.status === 'lost').length
  const totalProfit = stats?.profit || slips.reduce((sum, s) => {
    if (s.status === 'won') return sum + (s.potential_win || 0) - s.stake
    if (s.status === 'lost') return sum - s.stake
    return sum
  }, 0)
  const hitRate = stats?.hit_rate || (totalStaked > 0 ? (totalWon / (totalWon + totalLost || 1) * 100) : 0)

  const expandedRowRender = (record: BetSlip) => {
    const columns = [
      {
        title: '比赛',
        key: 'match',
        render: (_: any, r: Selection) => (
          <Space>
            <span style={{ fontWeight: 500 }}>{r.match_info.home_team}</span>
            <span style={{ color: '#888' }}>vs</span>
            <span style={{ fontWeight: 500 }}>{r.match_info.away_team}</span>
            {r.match_info.home_score !== null && (
              <Tag>{r.match_info.home_score} - {r.match_info.away_score}</Tag>
            )}
          </Space>
        ),
      },
      {
        title: '投注',
        dataIndex: 'bet_type',
        key: 'bet_type',
        width: 100,
        render: (v: string) => (
          <Tag color={betTypeColors[v]}>{betTypeLabels[v] || v}</Tag>
        ),
      },
      {
        title: '赔率',
        dataIndex: 'odds',
        key: 'odds',
        width: 80,
        render: (v: number) => <span style={{ fontWeight: 'bold' }}>{v.toFixed(2)}</span>,
      },
    ]

    return (
      <Table
        dataSource={record.selections}
        columns={columns}
        rowKey="id"
        size="small"
        pagination={false}
        style={{ marginTop: -8 }}
      />
    )
  }

  const columns = [
    {
      title: '日期',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 120,
      render: (v: string) => dayjs(v).format('MM-DD HH:mm'),
    },
    {
      title: '类型',
      dataIndex: 'name',
      key: 'name',
      width: 80,
    },
    {
      title: '场次',
      dataIndex: 'selections_count',
      key: 'selections_count',
      width: 60,
      render: (v: number) => `${v}场`,
    },
    {
      title: '投注',
      dataIndex: 'stake',
      key: 'stake',
      width: 80,
      render: (v: number) => `${v}元`,
    },
    {
      title: '赔率',
      dataIndex: 'total_odds',
      key: 'total_odds',
      width: 80,
      render: (v: number | null) => v?.toFixed(2) || '-',
    },
    {
      title: '预期',
      dataIndex: 'potential_win',
      key: 'potential_win',
      width: 100,
      render: (v: number | null) => v ? `${v.toFixed(2)}元` : '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (v: string) => {
        const s = statusLabels[v] || { color: 'default', text: v }
        return <Tag color={s.color}>{s.text}</Tag>
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, r: BetSlip) => (
        <Space size="small">
          {r.status === 'pending' && (
            <Button
              type="link"
              size="small"
              icon={<CheckCircleOutlined />}
              onClick={() => updateStatus(r.id, 'placed')}
            >
              已投注
            </Button>
          )}
          {r.status === 'placed' && (
            <>
              <Button
                type="link"
                size="small"
                icon={<CheckCircleOutlined />}
                style={{ color: '#52c41a' }}
                onClick={() => updateStatus(r.id, 'won')}
              >
                中奖
              </Button>
              <Button
                type="link"
                size="small"
                icon={<CloseCircleOutlined />}
                style={{ color: '#ff4d4f' }}
                onClick={() => updateStatus(r.id, 'lost')}
              >
                未中
              </Button>
            </>
          )}
          <Popconfirm
            title="删除此记录？"
            onConfirm={() => deleteSlip(r.id)}
            okText="是"
            cancelText="否"
          >
            <Button type="text" danger size="small" icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <HistoryOutlined style={{ marginRight: 8 }} />
          投注记录
        </h2>
        <Button icon={<ReloadOutlined />} onClick={handleRefresh}>
          刷新
        </Button>
      </div>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="总投注"
              value={totalStaked}
              suffix="元"
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="中奖"
              value={totalWon}
              valueStyle={{ color: '#52c41a' }}
              suffix="单"
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="未中"
              value={totalLost}
              valueStyle={{ color: '#ff4d4f' }}
              suffix="单"
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="盈亏"
              value={totalProfit}
              precision={2}
              suffix="元"
              valueStyle={{ color: totalProfit >= 0 ? '#52c41a' : '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="命中率"
              value={hitRate}
              precision={1}
              suffix="%"
              valueStyle={{ color: hitRate >= 50 ? '#52c41a' : '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="EV/ROI"
              value={stats?.ev || 0}
              precision={1}
              suffix="%"
              valueStyle={{ color: (stats?.ev || 0) >= 0 ? '#52c41a' : '#ff4d4f' }}
            />
          </Card>
        </Col>
      </Row>

      {/* EV说明 */}
      <Card size="small" style={{ marginBottom: 16, background: '#f0f5ff' }}>
        <Row gutter={16} align="middle">
          <Col>
            <span style={{ fontWeight: 500 }}>指标说明：</span>
          </Col>
          <Col>
            <span><b>命中率</b> = 中奖单数 ÷ 已结算单数</span>
          </Col>
          <Col>
            <span><b>EV</b> = (盈利 - 亏损) ÷ 总投注额（正值表示长期有利）</span>
          </Col>
          <Col>
            <span><b>ROI</b> = (总中奖 - 总投注) ÷ 总投注 × 100%</span>
          </Col>
        </Row>
      </Card>

      {/* 价值投注（发现）专门统计 */}
      <Card size="small" style={{ marginBottom: 16, background: '#fffbe6' }}>
        <Row gutter={16} align="middle">
          <Col span={24}>
            <span style={{ fontWeight: 600, fontSize: 16, color: '#faad14' }}>
              <ThunderboltOutlined style={{ marginRight: 8 }} />
              价值投注（发现）统计
            </span>
          </Col>
        </Row>
        <Row gutter={16} style={{ marginTop: 12 }}>
          <Col span={4}>
            <Statistic
              title="发现单数"
              value={valueStats?.value_bets?.total || 0}
              suffix="单"
              valueStyle={{ color: '#faad14' }}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="命中率"
              value={valueStats?.value_bets?.hit_rate || 0}
              precision={1}
              suffix="%"
              valueStyle={{ color: (valueStats?.value_bets?.hit_rate || 0) >= 50 ? '#52c41a' : '#ff4d4f' }}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="中奖"
              value={valueStats?.value_bets?.won || 0}
              suffix="单"
              valueStyle={{ color: '#52c41a' }}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="未中"
              value={valueStats?.value_bets?.lost || 0}
              suffix="单"
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="平均冷门赔率"
              value={valueStats?.value_bets?.avg_odds || 0}
              precision={2}
              valueStyle={{ color: '#1890ff' }}
            />
          </Col>
          <Col span={4}>
            <Statistic
              title="赔率范围"
              value={`${valueStats?.value_bets?.min_odds?.toFixed(2) || 0} ~ ${valueStats?.value_bets?.max_odds?.toFixed(2) || 0}`}
              valueStyle={{ fontSize: 14 }}
            />
          </Col>
        </Row>
        <Row gutter={16} style={{ marginTop: 8 }}>
          <Col span={24}>
            <span style={{ fontSize: 12, color: '#888' }}>
              <b>冷门赔率说明：</b>价值投注（发现）通常对应高赔率选项，平均赔率越高说明抓到的冷门越大
            </span>
          </Col>
        </Row>
      </Card>

      {/* 记录列表 */}
      <Card>
        {slips.length === 0 ? (
          <Empty description="暂无投注记录" />
        ) : (
          <Table
            dataSource={slips}
            columns={columns}
            rowKey="id"
            loading={loading}
            expandable={{
              expandedRowRender,
              expandedRowKeys: expandedRows,
              onExpand: (expanded, record) => {
                setExpandedRows(expanded ? [record.id] : [])
              },
            }}
            pagination={{ pageSize: 10 }}
          />
        )}
      </Card>
    </div>
  )
}
