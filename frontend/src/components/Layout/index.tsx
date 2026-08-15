import { Layout, Menu } from 'antd'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import {
  DashboardOutlined,
  TrophyOutlined,
  ThunderboltOutlined,
  TeamOutlined,
  CloudDownloadOutlined,
  HistoryOutlined,
  RiseOutlined,
  BarChartOutlined,
  SettingOutlined,
  LinkOutlined,
  ExperimentOutlined,
  FireOutlined,
  DollarOutlined,
  DatabaseOutlined,
  UploadOutlined,
} from '@ant-design/icons'

const { Header: AntHeader, Sider, Content } = Layout

const menuItems = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: '仪表盘' },
  { key: '/matches', icon: <TrophyOutlined />, label: '比赛管理' },
  { key: '/collection', icon: <CloudDownloadOutlined />, label: '数据采集' },
  { key: '/prediction', icon: <ThunderboltOutlined />, label: '预测分析' },
  { key: '/accuracy', icon: <RiseOutlined />, label: '命中率统计' },
  { key: '/teams', icon: <TeamOutlined />, label: '球队数据' },
  { key: '/bet-history', icon: <HistoryOutlined />, label: '投注记录' },
  { key: '/league-settings', icon: <SettingOutlined />, label: '联赛参数' },
    { key: '/data-import', icon: <UploadOutlined />, label: '数据导入' },
  { key: '/parlay', icon: <LinkOutlined />, label: '组单生成' },
  { key: '/daily-parlay', icon: <FireOutlined />, label: '每日2串1' },
  { key: '/double-parlay', icon: <ThunderboltOutlined />, label: '双选2串1' },
    { key: '/value-double', icon: <DollarOutlined />, label: '高赔双选' },
        { key: '/value-double-v2', icon: <ThunderboltOutlined />, label: '双选策略V2' },
    { key: '/backtest', icon: <ExperimentOutlined />, label: '回测系统' },
      { key: '/league/K1', icon: <DatabaseOutlined />, label: '联赛数据' },
]

export default function MainLayout() {
  const navigate = useNavigate()
  const location = useLocation()

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider theme="dark" breakpoint="lg" collapsedWidth={80}>
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontSize: 18,
            fontWeight: 'bold',
          }}
        >
          ⚽ 足球预测
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <AntHeader
          style={{
            background: '#fff',
            padding: '0 24px',
            fontSize: 16,
            fontWeight: 500,
            boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
          }}
        >
          足球彩票预测系统
        </AntHeader>
        <Content style={{ margin: 24 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
