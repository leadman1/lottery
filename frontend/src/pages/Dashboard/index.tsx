import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Col, Row, Statistic, Table, Tag, List, Space } from 'antd'
import {
  TrophyOutlined, TeamOutlined, DatabaseOutlined,
  MedicineBoxOutlined, HistoryOutlined, ThunderboltOutlined,
  RightOutlined, BarChartOutlined,
} from '@ant-design/icons'
import axios from 'axios'
import dayjs from 'dayjs'
import GitBackupPanel from '../../components/GitBackupPanel'

const api = axios.create({ baseURL: '/api' })

interface Stats {
  total_matches: number
  total_teams: number
  total_odds: number
  total_injuries: number
  total_h2h: number
  total_form: number
  scheduled: number
  finished: number
  leagues: Array<{ name: string; count: number }>
  upcoming_matches: Array<{
    id: number; league: string
    home_team: string; away_team: string
    match_time: string
  }>
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [stats, setStats] = useState<Stats | null>(null)

  useEffect(() => {
    api.get('/fetch/stats').then(({ data }) => setStats(data)).catch(() => {})
  }, [])

  if (!stats) {
    return <div style={{ textAlign: 'center', padding: 100, color: '#999' }}>加载中...</div>
  }

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>
        <BarChartOutlined style={{ marginRight: 8 }} />
        数据概览
      </h2>

      {/* 核心统计 */}
      <Row gutter={[16, 16]}>
        <Col xs={12} sm={8} lg={4}>
          <Card hoverable onClick={() => navigate('/matches')}>
            <Statistic title="比赛场次" value={stats.total_matches} prefix={<TrophyOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card hoverable onClick={() => navigate('/teams')}>
            <Statistic title="球队数量" value={stats.total_teams} prefix={<TeamOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card>
            <Statistic title="赔率记录" value={stats.total_odds} prefix={<DatabaseOutlined />} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card>
            <Statistic title="历史交锋" value={stats.total_h2h} prefix={<HistoryOutlined />} valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card>
            <Statistic title="近况记录" value={stats.total_form} prefix={<ThunderboltOutlined />} valueStyle={{ color: '#13c2c2' }} />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card>
            <Statistic title="伤停信息" value={stats.total_injuries} prefix={<MedicineBoxOutlined />} valueStyle={{ color: '#ff4d4f' }} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        {/* 即将开始的比赛 */}
        <Col xs={24} lg={14}>
          <Card
            title="即将开始的比赛"
            extra={<a onClick={() => navigate('/matches')}>查看全部 <RightOutlined /></a>}
          >
            <Table
              dataSource={stats.upcoming_matches}
              rowKey="id"
              size="small"
              pagination={false}
              columns={[
                { title: '联赛', dataIndex: 'league', width: 70, render: (v: string) => <Tag color="blue">{v}</Tag> },
                { title: '主队', dataIndex: 'home_team', width: 110 },
                {
                  title: '', key: 'vs', width: 40, align: 'center' as const,
                  render: () => <span style={{ color: '#ccc' }}>vs</span>,
                },
                { title: '客队', dataIndex: 'away_team', width: 110 },
                {
                  title: '时间', dataIndex: 'match_time', width: 120,
                  render: (v: string) => v ? dayjs(v).format('MM-DD HH:mm') : '-',
                },
                {
                  title: '', key: 'action', width: 60,
                  render: (_: unknown, r: { id: number }) => (
                    <a onClick={() => navigate(`/match/${r.id}`)}>详情</a>
                  ),
                },
              ]}
            />
          </Card>
        </Col>

        {/* 联赛分布 + 状态统计 */}
        <Col xs={24} lg={10}>
          <Card title="联赛分布" style={{ marginBottom: 16 }}>
            <List
              size="small"
              dataSource={stats.leagues}
              renderItem={(item) => (
                <List.Item>
                  <span>{item.name}</span>
                  <Tag>{item.count} 场</Tag>
                </List.Item>
              )}
            />
          </Card>
          <Card title="比赛状态">
            <Space size="large">
              <Statistic title="未开始" value={stats.scheduled} valueStyle={{ color: '#faad14', fontSize: 20 }} />
              <Statistic title="已结束" value={stats.finished} valueStyle={{ color: '#52c41a', fontSize: 20 }} />
              <Statistic title="总计" value={stats.total_matches} valueStyle={{ color: '#1890ff', fontSize: 20 }} />
            </Space>
          </Card>
        </Col>
      </Row>

      {/* 版本备份记录 */}
      <GitBackupPanel />
    </div>
  )
}
