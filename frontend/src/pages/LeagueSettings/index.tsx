import { useState, useEffect } from 'react'
import {
  Card, Row, Col, Button, InputNumber, Slider, Tag, Space,
  message, Spin, Alert, Tooltip, Popconfirm, Typography,
  Table, Switch, Select,
} from 'antd'
import {
  SettingOutlined, SaveOutlined, UndoOutlined,
  InfoCircleOutlined, ExperimentOutlined, ThunderboltOutlined,
  PlusOutlined, DeleteOutlined,
} from '@ant-design/icons'
import axios from 'axios'

const { Title, Text } = Typography
const API = 'http://localhost:8000/api'

// 价值投注规则
interface ValueBetRule {
  direction: string
  min_odds: number
  max_odds: number
  min_deviation: number
  min_evidence: number
  enabled: boolean
}

// 冷门发现规则
interface ColdSurpriseRule {
  favorite_odds_max: number
  upset_type: string
  min_upset_rate: number
  min_evidence: number
  enabled: boolean
}

// 赔率陷阱规则
interface TrapRule {
  direction: string
  odds_range: string
  min_odds: number
  max_odds: number
  max_actual_rate: number
  enabled: boolean
}

interface LeagueConfig {
  id?: number
  league_code: string
  league_name: string
  weight_elo: number
  weight_odds: number
  weight_form: number
  weight_h2h: number
  weight_injury: number
  weight_league: number
  home_advantage: number
  home_win_baseline: number
  away_win_baseline: number
  draw_baseline: number
  draw_delta: number
  draw_max: number
  draw_min: number
  confidence_threshold: number
  min_prob_diff: number
  strong_recommend_threshold: number
  discovery_threshold: number
  value_odds_min: number
  value_odds_max: number
  poisson_lambda_cap: number
  poisson_home_boost: number
  form_window: number
  form_decay: number
  form_away_discount: number
  // 冷门发现规则
  value_bet_rules: ValueBetRule[]
  cold_surprise_rules: ColdSurpriseRule[]
  trap_rules: TrapRule[]
  enable_cold_surprise: boolean
  enable_value_bet: boolean
  enable_trap_detection: boolean
  is_custom: number
  source: string
}

export default function LeagueSettings() {
  const [configs, setConfigs] = useState<LeagueConfig[]>([])
  const [selected, setSelected] = useState<string>('')
  const [form, setForm] = useState<Partial<LeagueConfig>>({})
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)

  // 加载所有联赛配置
  const loadConfigs = async () => {
    setLoading(true)
    try {
      const res = await axios.get(`${API}/league-config/list`)
      const cfgList = res.data.configs || []
      setConfigs(cfgList)
      if (cfgList.length > 0 && !selected) {
        setSelected(cfgList[0].league_code)
        setForm({
          ...cfgList[0],
          value_bet_rules: cfgList[0].value_bet_rules || [],
          cold_surprise_rules: cfgList[0].cold_surprise_rules || [],
          trap_rules: cfgList[0].trap_rules || [],
        })
      } else if (selected) {
        const cfg = cfgList.find((c: LeagueConfig) => c.league_code === selected)
        if (cfg) {
          setForm({
            ...cfg,
            value_bet_rules: cfg.value_bet_rules || [],
            cold_surprise_rules: cfg.cold_surprise_rules || [],
            trap_rules: cfg.trap_rules || [],
          })
        }
      }
    } catch (e) {
      message.error('加载联赛配置失败')
    }
    setLoading(false)
  }

  useEffect(() => { loadConfigs() }, [])

  // 选择联赛
  const handleSelect = (code: string) => {
    setSelected(code)
    const cfg = configs.find(c => c.league_code === code)
    if (cfg) {
      setForm({
        ...cfg,
        value_bet_rules: cfg.value_bet_rules || [],
        cold_surprise_rules: cfg.cold_surprise_rules || [],
        trap_rules: cfg.trap_rules || [],
      })
    }
  }

  // 更新表单字段
  const updateField = (key: string, value: number) => {
    setForm(prev => ({ ...prev, [key]: value }))
  }

  // 保存配置
  const handleSave = async () => {
    if (!selected) return
    setSaving(true)
    try {
      await axios.put(`${API}/league-config/${selected}`, form)
      message.success(`${selected} 参数已保存，下次预测生效`)
      loadConfigs()
    } catch (e) {
      message.error('保存失败')
    }
    setSaving(false)
  }

  // 重置配置
  const handleReset = async () => {
    if (!selected) return
    try {
      const res = await axios.post(`${API}/league-config/${selected}/reset`)
      message.success(res.data.message)
      if (res.data.config) {
        setForm({
          ...res.data.config,
          value_bet_rules: res.data.config.value_bet_rules || [],
          cold_surprise_rules: res.data.config.cold_surprise_rules || [],
          trap_rules: res.data.config.trap_rules || [],
        })
      }
      loadConfigs()
    } catch (e) {
      message.error('重置失败')
    }
  }

  // 规则增删改
  const updateValueBetRule = (index: number, field: string, value: any) => {
    const rules = [...(form.value_bet_rules || [])]
    rules[index] = { ...rules[index], [field]: value }
    setForm(prev => ({ ...prev, value_bet_rules: rules }))
  }

  const addValueBetRule = () => {
    const rules = [...(form.value_bet_rules || [])]
    rules.push({ direction: 'away', min_odds: 3.0, max_odds: 10.0, min_deviation: 0.03, min_evidence: 30, enabled: true })
    setForm(prev => ({ ...prev, value_bet_rules: rules }))
  }

  const removeValueBetRule = (index: number) => {
    const rules = [...(form.value_bet_rules || [])]
    rules.splice(index, 1)
    setForm(prev => ({ ...prev, value_bet_rules: rules }))
  }

  const updateColdSurpriseRule = (index: number, field: string, value: any) => {
    const rules = [...(form.cold_surprise_rules || [])]
    rules[index] = { ...rules[index], [field]: value }
    setForm(prev => ({ ...prev, cold_surprise_rules: rules }))
  }

  const addColdSurpriseRule = () => {
    const rules = [...(form.cold_surprise_rules || [])]
    rules.push({ favorite_odds_max: 3.0, upset_type: 'away_win', min_upset_rate: 0.20, min_evidence: 30, enabled: true })
    setForm(prev => ({ ...prev, cold_surprise_rules: rules }))
  }

  const removeColdSurpriseRule = (index: number) => {
    const rules = [...(form.cold_surprise_rules || [])]
    rules.splice(index, 1)
    setForm(prev => ({ ...prev, cold_surprise_rules: rules }))
  }

  const updateTrapRule = (index: number, field: string, value: any) => {
    const rules = [...(form.trap_rules || [])]
    rules[index] = { ...rules[index], [field]: value }
    setForm(prev => ({ ...prev, trap_rules: rules }))
  }

  const addTrapRule = () => {
    const rules = [...(form.trap_rules || [])]
    rules.push({ direction: 'draw', odds_range: '3.0-3.5', min_odds: 3.0, max_odds: 3.5, max_actual_rate: 0.30, enabled: true })
    setForm(prev => ({ ...prev, trap_rules: rules }))
  }

  const removeTrapRule = (index: number) => {
    const rules = [...(form.trap_rules || [])]
    rules.splice(index, 1)
    setForm(prev => ({ ...prev, trap_rules: rules }))
  }

  // 权重总和
  const weightSum = (form.weight_elo || 0) + (form.weight_odds || 0) +
    (form.weight_form || 0) + (form.weight_h2h || 0) +
    (form.weight_injury || 0) + (form.weight_league || 0)

  const currentCfg = configs.find(c => c.league_code === selected)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>
          <SettingOutlined style={{ marginRight: 8 }} />
          联赛参数设置
        </Title>
        <Space>
          <Tag color={currentCfg?.source === 'db' ? 'orange' : 'blue'}>
            {currentCfg?.source === 'db' ? '已自定义' : '系统预设'}
          </Tag>
        </Space>
      </div>

      <Alert
        message="参数说明"
        description="修改联赛参数后，新的预测将使用更新后的参数。权重总和必须等于1.0。置信度门禁越高，推荐越严格（减少推荐数量但提高质量）。"
        type="info"
        showIcon
        icon={<InfoCircleOutlined />}
        style={{ marginBottom: 16 }}
        closable
      />

      <Row gutter={16}>
        {/* 左侧：联赛列表 */}
        <Col span={6}>
          <Card size="small" title="联赛列表" loading={loading}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {configs.map(cfg => (
                <Button
                  key={cfg.league_code}
                  type={selected === cfg.league_code ? 'primary' : 'text'}
                  block
                  style={{ textAlign: 'left' }}
                  onClick={() => handleSelect(cfg.league_code)}
                >
                  <Space>
                    <span>{cfg.league_name}</span>
                    {cfg.source === 'db' && <Tag color="orange" style={{ fontSize: 10 }}>自定义</Tag>}
                  </Space>
                </Button>
              ))}
            </div>
          </Card>
        </Col>

        {/* 右侧：参数编辑 */}
        <Col span={18}>
          {selected && form.league_code ? (
            <Spin spinning={saving}>
              {/* 因子权重 */}
              <Card
                size="small"
                title={<><ExperimentOutlined /> 因子权重配置</>}
                extra={
                  <Tag color={Math.abs(weightSum - 1.0) < 0.001 ? 'green' : 'red'}>
                    权重总和: {weightSum.toFixed(2)} {Math.abs(weightSum - 1.0) < 0.001 ? '✓' : '≠1.0'}
                  </Tag>
                }
                style={{ marginBottom: 16 }}
              >
                <Row gutter={[16, 12]}>
                  <Col span={8}>
                    <Text type="secondary">ELO实力</Text>
                    <Slider min={0} max={0.5} step={0.01} value={form.weight_elo}
                      onChange={v => updateField('weight_elo', v)}
                      marks={{ 0: '0', 0.25: '25%', 0.5: '50%' }} />
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">赔率共识</Text>
                    <Slider min={0} max={0.5} step={0.01} value={form.weight_odds}
                      onChange={v => updateField('weight_odds', v)}
                      marks={{ 0: '0', 0.2: '20%', 0.5: '50%' }} />
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">近况状态</Text>
                    <Slider min={0} max={0.5} step={0.01} value={form.weight_form}
                      onChange={v => updateField('weight_form', v)}
                      marks={{ 0: '0', 0.3: '30%', 0.5: '50%' }} />
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">历史交锋</Text>
                    <Slider min={0} max={0.3} step={0.01} value={form.weight_h2h}
                      onChange={v => updateField('weight_h2h', v)} />
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">伤停影响</Text>
                    <Slider min={0} max={0.3} step={0.01} value={form.weight_injury}
                      onChange={v => updateField('weight_injury', v)} />
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">联赛特性</Text>
                    <Slider min={0} max={0.2} step={0.01} value={form.weight_league}
                      onChange={v => updateField('weight_league', v)} />
                  </Col>
                </Row>
              </Card>

              {/* 主场优势 & 基线 */}
              <Card size="small" title="主场优势 & 联赛基线" style={{ marginBottom: 16 }}>
                <Row gutter={[16, 12]}>
                  <Col span={6}>
                    <Text type="secondary">主场优势系数</Text>
                    <Tooltip title="1.10表示主场+10%加成，K联赛仅1.02">
                      <InputNumber style={{ width: '100%' }} min={0.9} max={1.3} step={0.01}
                        value={form.home_advantage} onChange={v => updateField('home_advantage', v || 1.1)} />
                    </Tooltip>
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">主胜率基线</Text>
                    <InputNumber style={{ width: '100%' }} min={0.2} max={0.6} step={0.01}
                      value={form.home_win_baseline} onChange={v => updateField('home_win_baseline', v || 0.42)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">客胜率基线</Text>
                    <InputNumber style={{ width: '100%' }} min={0.2} max={0.5} step={0.01}
                      value={form.away_win_baseline} onChange={v => updateField('away_win_baseline', v || 0.3)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">平局率基线</Text>
                    <InputNumber style={{ width: '100%' }} min={0.15} max={0.4} step={0.01}
                      value={form.draw_baseline} onChange={v => updateField('draw_baseline', v || 0.28)} />
                  </Col>
                </Row>
              </Card>

              {/* 置信度门禁 */}
              <Card size="small" title="置信度门禁 & 推荐门槛" style={{ marginBottom: 16 }}>
                <Row gutter={[16, 12]}>
                  <Col span={8}>
                    <Text type="secondary">最低置信度门槛</Text>
                    <Tooltip title="低于此值的预测将显示'观望'">
                      <InputNumber style={{ width: '100%' }} min={0.3} max={0.7} step={0.01}
                        value={form.confidence_threshold} onChange={v => updateField('confidence_threshold', v || 0.45)} />
                    </Tooltip>
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">最小概率差</Text>
                    <Tooltip title="推荐方向需领先第二名的最小差距">
                      <InputNumber style={{ width: '100%' }} min={0.03} max={0.2} step={0.01}
                        value={form.min_prob_diff} onChange={v => updateField('min_prob_diff', v || 0.08)} />
                    </Tooltip>
                  </Col>
                  <Col span={8}>
                    <Text type="secondary">强烈推荐门槛</Text>
                    <InputNumber style={{ width: '100%' }} min={0.45} max={0.7} step={0.01}
                      value={form.strong_recommend_threshold} onChange={v => updateField('strong_recommend_threshold', v || 0.55)} />
                  </Col>
                </Row>
              </Card>

              {/* 平局修正 & 泊松 & 近况 */}
              <Card size="small" title="高级参数" style={{ marginBottom: 16 }}>
                <Row gutter={[16, 12]}>
                  <Col span={6}>
                    <Text type="secondary">平局修正δ</Text>
                    <InputNumber style={{ width: '100%' }} min={0} max={0.15} step={0.01}
                      value={form.draw_delta} onChange={v => updateField('draw_delta', v || 0.04)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">平局率上限</Text>
                    <InputNumber style={{ width: '100%' }} min={0.25} max={0.5} step={0.01}
                      value={form.draw_max} onChange={v => updateField('draw_max', v || 0.35)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">泊松λ上界</Text>
                    <InputNumber style={{ width: '100%' }} min={1.5} max={3.5} step={0.1}
                      value={form.poisson_lambda_cap} onChange={v => updateField('poisson_lambda_cap', v || 2.5)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">近况窗口(场)</Text>
                    <InputNumber style={{ width: '100%' }} min={3} max={10} step={1}
                      value={form.form_window} onChange={v => updateField('form_window', v || 5)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">近况衰减系数</Text>
                    <InputNumber style={{ width: '100%' }} min={0.6} max={0.95} step={0.01}
                      value={form.form_decay} onChange={v => updateField('form_decay', v || 0.85)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">客场得分折扣</Text>
                    <InputNumber style={{ width: '100%' }} min={0.7} max={1.0} step={0.01}
                      value={form.form_away_discount} onChange={v => updateField('form_away_discount', v || 0.9)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">发现偏差门槛</Text>
                    <InputNumber style={{ width: '100%' }} min={0.03} max={0.15} step={0.01}
                      value={form.discovery_threshold} onChange={v => updateField('discovery_threshold', v || 0.05)} />
                  </Col>
                  <Col span={6}>
                    <Text type="secondary">主场λ加成</Text>
                    <InputNumber style={{ width: '100%' }} min={1.0} max={1.3} step={0.01}
                      value={form.poisson_home_boost} onChange={v => updateField('poisson_home_boost', v || 1.1)} />
                  </Col>
                </Row>
              </Card>

              {/* 分析开关 */}
              <Card size="small" title={<><ThunderboltOutlined /> 冷门发现分析开关</>} style={{ marginBottom: 16 }}>
                <Space size="large">
                  <Space>
                    <Switch checked={form.enable_cold_surprise} onChange={v => setForm(prev => ({ ...prev, enable_cold_surprise: v }))} />
                    <Text>冷门发现</Text>
                  </Space>
                  <Space>
                    <Switch checked={form.enable_value_bet} onChange={v => setForm(prev => ({ ...prev, enable_value_bet: v }))} />
                    <Text>价值投注</Text>
                  </Space>
                  <Space>
                    <Switch checked={form.enable_trap_detection} onChange={v => setForm(prev => ({ ...prev, enable_trap_detection: v }))} />
                    <Text>赔率陷阱检测</Text>
                  </Space>
                </Space>
              </Card>

              {/* 价值投注规则 */}
              <Card size="small" title={<><ThunderboltOutlined /> 价值投注规则</>} extra={
                <Button size="small" icon={<PlusOutlined />} onClick={addValueBetRule}>添加规则</Button>
              } style={{ marginBottom: 16 }}>
                {(form.value_bet_rules || []).length === 0 ? (
                  <Text type="secondary">暂无规则，点击上方添加</Text>
                ) : (
                  <Table
                    size="small"
                    pagination={false}
                    dataSource={form.value_bet_rules?.map((rule, i) => ({ ...rule, key: i }))}
                    columns={[
                      { title: '启用', dataIndex: 'enabled', width: 60, render: (v: boolean, _: any, i: number) => (
                        <Switch checked={v} onChange={val => updateValueBetRule(i, 'enabled', val)} />
                      )},
                      { title: '方向', dataIndex: 'direction', width: 100, render: (v: string, _: any, i: number) => (
                        <Select value={v} style={{ width: 80 }} size="small"
                          onChange={val => updateValueBetRule(i, 'direction', val)}>
                          <Select.Option value="home">主胜</Select.Option>
                          <Select.Option value="draw">平局</Select.Option>
                          <Select.Option value="away">客胜</Select.Option>
                        </Select>
                      )},
                      { title: '最低赔率', dataIndex: 'min_odds', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={1.5} max={15} step={0.1} value={v}
                          onChange={val => updateValueBetRule(i, 'min_odds', val || 1.5)} style={{ width: 70 }} />
                      )},
                      { title: '最高赔率', dataIndex: 'max_odds', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={2} max={20} step={0.1} value={v}
                          onChange={val => updateValueBetRule(i, 'max_odds', val || 10)} style={{ width: 70 }} />
                      )},
                      { title: '最小偏差', dataIndex: 'min_deviation', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={0.01} max={0.2} step={0.01} value={v}
                          onChange={val => updateValueBetRule(i, 'min_deviation', val || 0.03)} style={{ width: 70 }} />
                      )},
                      { title: '最少样本', dataIndex: 'min_evidence', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={10} max={500} step={10} value={v}
                          onChange={val => updateValueBetRule(i, 'min_evidence', val || 30)} style={{ width: 70 }} />
                      )},
                      { title: '操作', width: 60, render: (_: any, __: any, i: number) => (
                        <Button size="small" danger icon={<DeleteOutlined />} onClick={() => removeValueBetRule(i)} />
                      )},
                    ]}
                  />
                )}
              </Card>

              {/* 冷门发现规则 */}
              <Card size="small" title={<><ThunderboltOutlined /> 冷门发现规则</>} extra={
                <Button size="small" icon={<PlusOutlined />} onClick={addColdSurpriseRule}>添加规则</Button>
              } style={{ marginBottom: 16 }}>
                {(form.cold_surprise_rules || []).length === 0 ? (
                  <Text type="secondary">暂无规则，点击上方添加</Text>
                ) : (
                  <Table
                    size="small"
                    pagination={false}
                    dataSource={form.cold_surprise_rules?.map((rule, i) => ({ ...rule, key: i }))}
                    columns={[
                      { title: '启用', dataIndex: 'enabled', width: 60, render: (v: boolean, _: any, i: number) => (
                        <Switch checked={v} onChange={val => updateColdSurpriseRule(i, 'enabled', val)} />
                      )},
                      { title: '低赔方上限', dataIndex: 'favorite_odds_max', width: 100, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={1.3} max={5} step={0.1} value={v}
                          onChange={val => updateColdSurpriseRule(i, 'favorite_odds_max', val || 2.5)} style={{ width: 80 }} />
                      )},
                      { title: '冷门类型', dataIndex: 'upset_type', width: 120, render: (v: string, _: any, i: number) => (
                        <Select value={v} style={{ width: 100 }} size="small"
                          onChange={val => updateColdSurpriseRule(i, 'upset_type', val)}>
                          <Select.Option value="away_win">客队赢(冷门)</Select.Option>
                          <Select.Option value="draw_win">平局(冷门)</Select.Option>
                        </Select>
                      )},
                      { title: '最小冷门率', dataIndex: 'min_upset_rate', width: 100, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={0.05} max={0.5} step={0.01} value={v}
                          onChange={val => updateColdSurpriseRule(i, 'min_upset_rate', val || 0.2)} style={{ width: 80 }} suffix="%" />
                      )},
                      { title: '最少样本', dataIndex: 'min_evidence', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={10} max={500} step={10} value={v}
                          onChange={val => updateColdSurpriseRule(i, 'min_evidence', val || 30)} style={{ width: 70 }} />
                      )},
                      { title: '操作', width: 60, render: (_: any, __: any, i: number) => (
                        <Button size="small" danger icon={<DeleteOutlined />} onClick={() => removeColdSurpriseRule(i)} />
                      )},
                    ]}
                  />
                )}
              </Card>

              {/* 赔率陷阱规则 */}
              <Card size="small" title={<><ThunderboltOutlined /> 赔率陷阱规则</>} extra={
                <Button size="small" icon={<PlusOutlined />} onClick={addTrapRule}>添加规则</Button>
              } style={{ marginBottom: 16 }}>
                {(form.trap_rules || []).length === 0 ? (
                  <Text type="secondary">暂无规则，点击上方添加</Text>
                ) : (
                  <Table
                    size="small"
                    pagination={false}
                    dataSource={form.trap_rules?.map((rule, i) => ({ ...rule, key: i }))}
                    columns={[
                      { title: '启用', dataIndex: 'enabled', width: 60, render: (v: boolean, _: any, i: number) => (
                        <Switch checked={v} onChange={val => updateTrapRule(i, 'enabled', val)} />
                      )},
                      { title: '方向', dataIndex: 'direction', width: 100, render: (v: string, _: any, i: number) => (
                        <Select value={v} style={{ width: 80 }} size="small"
                          onChange={val => updateTrapRule(i, 'direction', val)}>
                          <Select.Option value="home">主胜</Select.Option>
                          <Select.Option value="draw">平局</Select.Option>
                          <Select.Option value="away">客胜</Select.Option>
                        </Select>
                      )},
                      { title: '最低赔率', dataIndex: 'min_odds', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={1.5} max={15} step={0.1} value={v}
                          onChange={val => updateTrapRule(i, 'min_odds', val || 2.5)} style={{ width: 70 }} />
                      )},
                      { title: '最高赔率', dataIndex: 'max_odds', width: 90, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={2} max={20} step={0.1} value={v}
                          onChange={val => updateTrapRule(i, 'max_odds', val || 5)} style={{ width: 70 }} />
                      )},
                      { title: '最大实际率', dataIndex: 'max_actual_rate', width: 100, render: (v: number, _: any, i: number) => (
                        <InputNumber size="small" min={0.1} max={0.5} step={0.01} value={v}
                          onChange={val => updateTrapRule(i, 'max_actual_rate', val || 0.3)} style={{ width: 80 }} suffix="%" />
                      )},
                      { title: '操作', width: 60, render: (_: any, __: any, i: number) => (
                        <Button size="small" danger icon={<DeleteOutlined />} onClick={() => removeTrapRule(i)} />
                      )},
                    ]}
                  />
                )}
              </Card>

              {/* 操作按钮 */}
              <Space>
                <Button type="primary" icon={<SaveOutlined />} onClick={handleSave} loading={saving}
                  disabled={Math.abs(weightSum - 1.0) >= 0.001}>
                  保存配置
                </Button>
                <Popconfirm title="确定重置为系统预设值？" onConfirm={handleReset}>
                  <Button icon={<UndoOutlined />}>重置为预设</Button>
                </Popconfirm>
                {Math.abs(weightSum - 1.0) >= 0.001 && (
                  <Text type="danger">权重总和必须等于1.0（当前: {weightSum.toFixed(2)}）</Text>
                )}
              </Space>
            </Spin>
          ) : (
            <Card><Text type="secondary">请选择一个联赛</Text></Card>
          )}
        </Col>
      </Row>
    </div>
  )
}
