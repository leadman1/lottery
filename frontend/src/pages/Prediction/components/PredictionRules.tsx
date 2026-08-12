import { useState, useEffect } from 'react';
import { Card, Table, Tag, Typography, Collapse, Spin, message } from 'antd';
import { FileTextOutlined, CalculatorOutlined, ExperimentOutlined, LockOutlined } from '@ant-design/icons';

const { Title, Text } = Typography;
const { Panel } = Collapse;

interface Rule {
  key: string;
  name: string;
  formula: string;
  description: string;
  config_value: string;
}

interface CategoryData {
  rules: Rule[];
  icon: React.ReactNode;
  color: string;
}

const categoryConfig: Record<string, { icon: React.ReactNode; color: string; order: number }> = {
  '三源融合': { icon: <ExperimentOutlined />, color: '#1890ff', order: 1 },
  'EV计算': { icon: <CalculatorOutlined />, color: '#722ed1', order: 2 },
  'EV门禁': { icon: <LockOutlined />, color: '#f5222d', order: 3 },
  '冷门处理': { icon: <FileTextOutlined />, color: '#fa8c16', order: 4 },
  '预测方向': { icon: <CalculatorOutlined />, color: '#52c41a', order: 5 },
  '推荐星级': { icon: <FileTextOutlined />, color: '#13c2c2', order: 6 },
  '修正层': { icon: <ExperimentOutlined />, color: '#eb2f96', order: 7 },
};

export default function PredictionRules() {
  const [loading, setLoading] = useState(true);
  const [rules, setRules] = useState<Record<string, Rule[]>>({});

  useEffect(() => {
    fetchRules();
  }, []);

  const fetchRules = async () => {
    try {
      const res = await fetch('/api/predictions/rules');
      const data = await res.json();
      if (data.success) {
        setRules(data.categories);
      }
    } catch (err) {
      message.error('获取计算规则失败');
    } finally {
      setLoading(false);
    }
  };

  const getColumns = (category: string) => [
    {
      title: '规则名称',
      dataIndex: 'name',
      key: 'name',
      width: 180,
      render: (text: string, record: Rule) => (
        <Text strong style={{ color: categoryConfig[category]?.color }}>{text}</Text>
      ),
    },
    {
      title: '计算公式',
      dataIndex: 'formula',
      key: 'formula',
      width: 250,
      render: (text: string) => (
        <Text code style={{ fontSize: 12 }}>{text || '-'}</Text>
      ),
    },
    {
      title: '说明',
      dataIndex: 'description',
      key: 'description',
    },
    {
      title: '配置值',
      dataIndex: 'config_value',
      key: 'config_value',
      width: 150,
      render: (text: string) => {
        if (!text) return '-';
        try {
          const obj = JSON.parse(text);
          return <Tag>{JSON.stringify(obj)}</Tag>;
        } catch {
          return <Tag>{text}</Tag>;
        }
      },
    },
  ];

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    );
  }

  const sortedCategories = Object.keys(rules).sort(
    (a, b) => (categoryConfig[a]?.order || 99) - (categoryConfig[b]?.order || 99)
  );

  return (
    <div style={{ padding: 24 }}>
      <Title level={4}>📐 预测分析计算规则</Title>
      
      <Collapse accordion>
        {sortedCategories.map((category) => {
          const config = categoryConfig[category] || { icon: <FileTextOutlined />, color: '#666', order: 99 };
          return (
            <Panel
              key={category}
              header={
                <span style={{ fontSize: 15 }}>
                  <span style={{ color: config.color, marginRight: 8 }}>{config.icon}</span>
                  <strong>{category}</strong>
                  <Tag style={{ marginLeft: 8 }}>{rules[category].length}条规则</Tag>
                </span>
              }
            >
              <Table
                dataSource={rules[category]}
                columns={getColumns(category)}
                rowKey="key"
                pagination={false}
                size="small"
                bordered
              />
            </Panel>
          );
        })}
      </Collapse>

      <Card style={{ marginTop: 24, background: '#fafafa' }}>
        <Title level={5}>💡 置信度计算示例</Title>
        <div style={{ fontFamily: 'monospace', fontSize: 13 }}>
          <p><strong>例1:</strong> 概率=41%, EV=204%</p>
          <p>置信度 = min(0.41 × (1 + 2.04), 1.0) = <strong>100%</strong></p>
          <br />
          <p><strong>例2:</strong> 概率=27%, EV=32%</p>
          <p>置信度 = min(0.27 × (1 + 0.32), 1.0) = <strong>35.6%</strong></p>
          <br />
          <p><strong>例3:</strong> 概率=50%, EV=-10%</p>
          <p>置信度 = 0.50 (EV&lt;0时只用概率) = <strong>50%</strong></p>
        </div>
      </Card>
    </div>
  );
}
