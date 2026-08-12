import React, { useEffect, useState } from 'react'
import { Card, Table, Tag, Button, Space, message, Timeline, Modal, Input } from 'antd'
import { SyncOutlined, HistoryOutlined, CloudSyncOutlined, CheckCircleOutlined } from '@ant-design/icons'
import api from '../../api'

interface BackupLog {
  hash: string
  date: string
  message: string
}

interface BackupStatus {
  has_changes: boolean
  changed_files: number
  last_backup: BackupLog | null
  auto_backup_enabled: boolean
}

const GitBackupPanel: React.FC = () => {
  const [status, setStatus] = useState<BackupStatus | null>(null)
  const [logs, setLogs] = useState<BackupLog[]>([])
  const [loading, setLoading] = useState(false)
  const [backupLoading, setBackupLoading] = useState(false)
  const [showModal, setShowModal] = useState(false)
  const [backupMessage, setBackupMessage] = useState('')

  // 获取备份状态
  const fetchStatus = async () => {
    try {
      const res = await api.get('/git/status')
      if (res.data.success) {
        setStatus(res.data)
      }
    } catch (e) {
      console.error('获取备份状态失败', e)
    }
  }

  // 获取备份记录
  const fetchLogs = async () => {
    try {
      const res = await api.get('/git/logs?limit=30')
      if (res.data.success) {
        setLogs(res.data.logs)
      }
    } catch (e) {
      console.error('获取备份记录失败', e)
    }
  }

  useEffect(() => {
    fetchStatus()
    fetchLogs()
  }, [])

  // 手动备份
  const handleBackup = async () => {
    setBackupLoading(true)
    try {
      const res = await api.post('/git/backup', { message: backupMessage || undefined })
      if (res.data.success) {
        message.success(res.data.message)
        setShowModal(false)
        setBackupMessage('')
        fetchStatus()
        fetchLogs()
      } else {
        message.error(res.data.message || '备份失败')
      }
    } catch (e) {
      message.error('备份失败')
    } finally {
      setBackupLoading(false)
    }
  }

  const columns = [
    {
      title: '时间',
      dataIndex: 'date',
      key: 'date',
      width: 150,
    },
    {
      title: '版本',
      dataIndex: 'hash',
      key: 'hash',
      width: 100,
      render: (hash: string) => <Tag color="blue">{hash}</Tag>,
    },
    {
      title: '描述',
      dataIndex: 'message',
      key: 'message',
    },
  ]

  return (
    <Card
      title={
        <Space>
          <HistoryOutlined />
          版本备份记录
        </Space>
      }
      extra={
        <Space>
          {status?.has_changes && (
            <Tag color="orange">
              {status.changed_files} 个文件待备份
            </Tag>
          )}
          {status?.auto_backup_enabled && (
            <Tag icon={<CheckCircleOutlined />} color="success">
              自动备份已启用
            </Tag>
          )}
          <Button
            type="primary"
            icon={<SyncOutlined />}
            onClick={() => setShowModal(true)}
            loading={backupLoading}
          >
            立即备份
          </Button>
          <Button
            icon={<SyncOutlined spin={loading} />}
            onClick={() => { fetchStatus(); fetchLogs(); }}
            loading={loading}
          >
            刷新
          </Button>
        </Space>
      }
      size="small"
    >
      {/* 状态概览 */}
      <div style={{ marginBottom: 16, display: 'flex', gap: 16 }}>
        <div style={{ flex: 1, padding: 12, background: '#f5f5f5', borderRadius: 8 }}>
          <div style={{ color: '#888', fontSize: 12 }}>上次备份</div>
          <div style={{ fontSize: 16, fontWeight: 500 }}>
            {status?.last_backup?.date || '从未备份'}
          </div>
          <div style={{ color: '#666', fontSize: 12 }}>
            {status?.last_backup?.message || ''}
          </div>
        </div>
        <div style={{ padding: 12, background: '#f5f5f5', borderRadius: 8, minWidth: 120 }}>
          <div style={{ color: '#888', fontSize: 12 }}>备份记录</div>
          <div style={{ fontSize: 24, fontWeight: 500, color: '#1890ff' }}>{logs.length}</div>
          <div style={{ color: '#666', fontSize: 12 }}>次提交</div>
        </div>
      </div>

      {/* 备份历史表格 */}
      <Table
        columns={columns}
        dataSource={logs}
        rowKey="hash"
        size="small"
        pagination={{ pageSize: 10, showSizeChanger: false }}
        scroll={{ y: 300 }}
      />

      {/* 手动备份弹窗 */}
      <Modal
        title="手动备份"
        open={showModal}
        onCancel={() => setShowModal(false)}
        onOk={handleBackup}
        confirmLoading={backupLoading}
        okText="备份"
        cancelText="取消"
      >
        <div style={{ marginBottom: 16 }}>
          {status?.has_changes && (
            <div style={{ marginBottom: 16, color: '#faad14' }}>
              <CloudSyncOutlined /> 有 {status.changed_files} 个文件待备份
            </div>
          )}
        </div>
        <Input
          placeholder="输入备份描述（可选，默认使用时间戳）"
          value={backupMessage}
          onChange={e => setBackupMessage(e.target.value)}
        />
      </Modal>
    </Card>
  )
}

export default GitBackupPanel
