import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Table, Tag, Button, Space, Select, Modal, message, Statistic,
} from 'antd'
import {
  TrophyOutlined, CheckCircleOutlined, CloseCircleOutlined,
  ArrowLeftOutlined, ReloadOutlined,
} from '@ant-design/icons'
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

interface ParlayRecord {
  id: number
  combo_id: string
  combo_type: string
  total_odds: number
  confidence: number
  matches: any[]
  status: string
  stake: number
  profit: number
  created_at: string
  settled_at: string | null
  note: string | null
}

interface Stats {
  total: number
  pending: number
  won: number
  lost: number
  settled: number
  hit_rate: number
  total_profit: number
  by_type: Record<string, { total: number; won: number; hit_rate: number }>
}

export default function ParlayStats() {
  const navigate = useNavigate()
  const [records, setRecords] = useState<ParlayRecord[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(false)
  const [filterStatus, setFilterStatus] = useState<string>('all')
  const [settleModal, setSettleModal] = useState<{ visible: boolean; record: ParlayRecord | null }>({
    visible: false,
    record: null,
  })

  // 获取统计数据
  const fetchStats = async () => {
    try {
      const { data } = await api.get('/parlay-records/stats')
      setStats(data)
    } catch {
      message.error('获取统计失败')
    }
  }

  // 获取记录列表
  const fetchRecords = async () => {
    setLoading(true)
    try {
      const params = filterStatus !== 'all' ? `?status=${filterStatus}` : ''
      const { data } = await api.get(`/parlay-records/${params}`)
      setRecords(data.records)
    } catch {
      message.error('获取记录失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchStats()
    fetchRecords()
  }, [filterStatus])

  // 结算记录
  const handleSettle = async (status: 'won' | 'lost' | 'half') => {
    if (!settleModal.record) return

    try {
      await api.put(`/parlay-records/${settleModal.record.id}/settle`, { status })
      message.success('结算成功')
      setSettleModal({ visible: false, record: null })
      fetchStats()
      fetchRecords()
    } catch (err: any) {
      message.error(err.response?.data?.detail || '结算失败')
    }
  }

  // 删除记录
  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/parlay-records/${id}`)
      message.success('删除成功')
      fetchStats()
      fetchRecords()
    } catch {
      message.error('删除失败')
    }
  }

  const columns = [
    {
      title: '状态',
      dataIndex: 'status',
      width: 80,
      render: (v: string) => {
        const map: Record<string, { color: string; icon: any; label: string }> = {
          pending: { color: 'orange', icon: '⏳', label: '待结算' },
          won: { color: 'green', icon: '✓', label: '中奖' },
          lost: { color: 'red', icon: '✗', label: '未中' },
          half: { color: 'blue', icon: '½', label: '半中' },
        }
        const m = map[v] || map.pending
        return <Tag color={m.color}>{m.label}</Tag>
      },
    },
    {
      title: '组合',
      key: 'combo',
      render: (_: unknown, r: ParlayRecord) => (
        <Space direction="vertical" size={2}>
          {r.matches.map((m, i) => (
            <div key={i} style={{ fontSize: 12 }}>
              <Tag color="blue">{m.league}</Tag>
              {m.home_team} vs {m.away_team}
              <Tag color="green">{m.prediction}</Tag>
            </div>
          ))}
        </Space>
      ),
    },
    {
      title: '总赔率',
      dataIndex: 'total_odds',
      width: 80,
      render: (v: number) => <b style={{ color: '#722ed1' }}>{v.toFixed(2)}</b>,
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      width: 80,
      render: (v: number) => `${(v * 100).toFixed(0)}%`,
    },
    {
      title: '投注',
      dataIndex: 'stake',
      width: 70,
      render: (v: number) => `${v.toFixed(0)}元`,
    },
    {
      title: '盈利',
      dataIndex: 'profit',
      width: 80,
      render: (v: number, r: ParlayRecord) => {
        if (r.status === 'pending') return '-'
        const color = v > 0 ? '#52c41a' : v < 0 ? '#ff4d4f' : '#999'
        return <span style={{ color }}>{v > 0 ? '+' : ''}{v.toFixed(2)}元</span>
      },
    },
    {
      title: '类型',
      dataIndex: 'combo_type',
      width: 90,
      render: (v: string) => {
        const map: Record<string, string> = {
          value_bet: '价值投注',
          cold_surprise: '冷门组合',
          mixed: '混合型',
          normal: '普通',
        }
        return <Tag>{map[v] || v}</Tag>
      },
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      width: 100,
      render: (v: string) => new Date(v).toLocaleDateString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      width: 120,
      render: (_: unknown, r: ParlayRecord) => (
        <Space>
          {r.status === 'pending' && (
            <Button type="link" size="small" onClick={() => setSettleModal({ visible: true, record: r })}>
              结算
            </Button>
          )}
          <Button type="link" size="small" danger onClick={() => handleDelete(r.id)}>
            删除
          </Button>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>
          <TrophyOutlined style={{ marginRight: 8 }} />
          2串1命中率追踪
        </h2>
        <Space>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/parlay')}>
            返回组单
          </Button>
          <Button icon={<ReloadOutlined />} onClick={() => { fetchStats(); fetchRecords(); }}>
            刷新
          </Button>
        </Space>
      </div>

      {/* 统计卡片 */}
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={4}>
          <Card size="small">
            <Statistic title="总投注" value={stats?.total || 0} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic title="待结算" value={stats?.pending || 0} valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="已结算"
              value={stats?.settled || 0}
              suffix={<span style={{ fontSize: 12 }}>中{stats?.won || 0} / 错{stats?.lost || 0}</span>}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="命中率"
              value={stats?.hit_rate || 0}
              suffix="%"
              valueStyle={{ color: stats?.hit_rate && stats.hit_rate > 50 ? '#52c41a' : '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="总盈利"
              value={stats?.total_profit || 0}
              precision={2}
              suffix="元"
              valueStyle={{ color: (stats?.total_profit || 0) >= 0 ? '#52c41a' : '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="投资回报率"
              value={stats?.total && stats.total_profit ? ((stats.total_profit / (stats.total * 1)) * 100).toFixed(1) : '0'}
              suffix="%"
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 按类型统计 */}
      <Card size="small" style={{ marginBottom: 16 }}>
        <Row gutter={16}>
          {stats?.by_type && Object.entries(stats.by_type).map(([type, data]) => (
            <Col span={6} key={type}>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 12, color: '#999' }}>
                  {type === 'value_bet' ? '价值投注' : type === 'cold_surprise' ? '冷门组合' : type === 'mixed' ? '混合型' : '普通'}
                </div>
                <div style={{ fontSize: 24, fontWeight: 'bold' }}>
                  {data.hit_rate.toFixed(1)}%
                </div>
                <div style={{ fontSize: 12, color: '#666' }}>
                  {data.won} / {data.total}
                </div>
              </div>
            </Col>
          ))}
        </Row>
      </Card>

      {/* 筛选和记录列表 */}
      <Card
        title="投注记录"
        extra={
          <Select
            value={filterStatus}
            onChange={setFilterStatus}
            style={{ width: 120 }}
            options={[
              { value: 'all', label: '全部' },
              { value: 'pending', label: '待结算' },
              { value: 'won', label: '已中奖' },
              { value: 'lost', label: '未中奖' },
            ]}
          />
        }
      >
        <Table
          rowKey="id"
          columns={columns}
          dataSource={records}
          loading={loading}
          pagination={{ pageSize: 10 }}
          size="small"
        />
      </Card>

      {/* 结算弹窗 */}
      <Modal
        title="结算投注"
        open={settleModal.visible}
        onCancel={() => setSettleModal({ visible: false, record: null })}
        footer={null}
      >
        {settleModal.record && (
          <div>
            <p style={{ marginBottom: 16 }}>
              组合赔率: <b>{settleModal.record.total_odds.toFixed(2)}</b>
              <br />
              投注金额: <b>{settleModal.record.stake}元</b>
            </p>
            <Space>
              <Button
                type="primary"
                icon={<CheckCircleOutlined />}
                onClick={() => handleSettle('won')}
              >
                中奖
              </Button>
              <Button
                danger
                icon={<CloseCircleOutlined />}
                onClick={() => handleSettle('lost')}
              >
                未中
              </Button>
              <Button onClick={() => handleSettle('half')}>
                半中
              </Button>
            </Space>
          </div>
        )}
      </Modal>
    </div>
  )
}
