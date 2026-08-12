import { useEffect } from 'react'
import {
  Card, Table, Tag, Button, Space, InputNumber, Popconfirm,
  message, Empty, Divider, Typography, Row, Col
} from 'antd'
import {
  DeleteOutlined, ShoppingCartOutlined,
  ClearOutlined, CheckCircleOutlined
} from '@ant-design/icons'
import { useBetSlip } from '../../contexts/BetSlipContext'

const { Text } = Typography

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

export default function BetSlipPanel() {
  const { slip, refresh, clearSlip } = useBetSlip()

  useEffect(() => {
    refresh()
  }, [refresh])

  // 更新总金额
  const updateStake = async (newStake: number) => {
    if (!slip) return
    try {
      const response = await fetch(`/api/bet-slips/${slip.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ stake: newStake })
      })
      if (response.ok) {
        refresh()
      }
    } catch {
      message.error('更新失败')
    }
  }

  // 标记已投注
  const markAsPlaced = async () => {
    if (!slip) return
    try {
      const response = await fetch(`/api/bet-slips/${slip.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'placed' })
      })
      if (response.ok) {
        message.success('已标记为已投注')
        refresh()
      }
    } catch {
      message.error('操作失败')
    }
  }

  // 移除选择
  const removeSelection = async (selectionId: number) => {
    if (!slip) return
    try {
      const response = await fetch(`/api/bet-slips/${slip.id}/selections/${selectionId}`, {
        method: 'DELETE'
      })
      if (response.ok) {
        refresh()
        message.success('已移除')
      }
    } catch {
      message.error('移除失败')
    }
  }

  // 按比赛分组显示
  const groupedSelections = () => {
    if (!slip) return []

    const groups: Record<string, any[]> = {}
    for (const s of slip.selections) {
      const key = s.selection_group || `match_${s.match_id}`
      if (!groups[key]) groups[key] = []
      groups[key].push(s)
    }
    return Object.entries(groups).map(([groupId, selections]) => ({
      groupId,
      selections,
      matchInfo: selections[0]?.match_info
    }))
  }

  const columns = [
    {
      title: '比赛',
      key: 'match',
      render: (_: any, r: any) => (
        <div>
          <div style={{ fontWeight: 500 }}>
            {r.matchInfo.home_team} vs {r.matchInfo.away_team}
          </div>
          <div style={{ fontSize: 12, color: '#888' }}>
            {r.matchInfo.league} {r.matchInfo.round}
          </div>
        </div>
      ),
    },
    {
      title: '选择',
      key: 'selections',
      render: (_: any, r: any) => (
        <Space wrap>
          {r.selections.map((s: any) => (
            <Tag key={s.id} color={betTypeColors[s.bet_type]}>
              {betTypeLabels[s.bet_type]} {s.odds.toFixed(2)}
            </Tag>
          ))}
        </Space>
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 60,
      render: (_: any, r: any) => (
        <Popconfirm
          title="移除此比赛的所有选择？"
          onConfirm={() => r.selections.forEach((s: any) => removeSelection(s.id))}
          okText="是"
          cancelText="否"
        >
          <Button type="text" danger size="small" icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ]

  if (!slip) {
    return (
      <Card
        size="small"
        title={
          <Space>
            <ShoppingCartOutlined />
            <span>投注选单</span>
          </Space>
        }
        extra={<Tag>空</Tag>}
        style={{ marginBottom: 16 }}
      >
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="点击比赛赔率添加到选单"
        />
      </Card>
    )
  }

  const groups = groupedSelections()
  const totalBets = slip.total_bets || 1
  const unitPrice = slip.unit_price || 2

  return (
    <Card
      size="small"
      title={
        <Space>
          <ShoppingCartOutlined />
          <span>投注选单</span>
          <Tag color="blue">{slip.selections_count}场 {totalBets}注</Tag>
        </Space>
      }
      extra={
        <Space>
          <Popconfirm
            title="清空所有选择？"
            onConfirm={clearSlip}
            okText="是"
            cancelText="否"
          >
            <Button type="text" danger size="small" icon={<ClearOutlined />}>
              清空
            </Button>
          </Popconfirm>
        </Space>
      }
      style={{ marginBottom: 16 }}
    >
      <Table
        dataSource={groups}
        columns={columns}
        rowKey="groupId"
        size="small"
        pagination={false}
        scroll={{ y: 200 }}
      />

      <Divider style={{ margin: '12px 0' }} />

      <Row gutter={16}>
        <Col span={8}>
          <Text type="secondary">总金额</Text>
          <InputNumber
            value={slip.stake}
            min={2}
            max={99999}
            step={2}
            style={{ width: '100%', marginTop: 4 }}
            onChange={(v) => v && updateStake(v)}
            addonAfter="元"
          />
          <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
            {totalBets}注 × {unitPrice}元/注
          </div>
        </Col>

        <Col span={8}>
          <Text type="secondary">赔率范围</Text>
          <div style={{ fontSize: 18, fontWeight: 'bold', marginTop: 4 }}>
            {slip.min_odds?.toFixed(2)} ~ {slip.max_odds?.toFixed(2)}
          </div>
        </Col>

        <Col span={8}>
          <Text type="secondary">预期中奖</Text>
          <div style={{ fontSize: 20, fontWeight: 'bold', color: '#52c41a', marginTop: 4 }}>
            {slip.potential_win_min?.toFixed(2)} ~ {slip.potential_win_max?.toFixed(2)} 元
          </div>
        </Col>
      </Row>

      <Divider style={{ margin: '12px 0' }} />

      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <Popconfirm
          title="确认已投注？"
          description="投注后将清空当前选单"
          onConfirm={markAsPlaced}
          okText="确认"
          cancelText="取消"
        >
          <Button type="primary" icon={<CheckCircleOutlined />} size="large">
            确认投注 ({slip.stake}元)
          </Button>
        </Popconfirm>
      </div>
    </Card>
  )
}
