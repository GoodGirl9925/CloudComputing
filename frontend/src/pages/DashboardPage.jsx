import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Row, Col, Card, Statistic, Progress, Typography, List, Tag, Spin
} from 'antd'
import {
  BookOutlined, CheckCircleOutlined, CloseCircleOutlined,
  TrophyOutlined, FireOutlined
} from '@ant-design/icons'
import { userService, knowledgeBaseService } from '../services/knowledgeService'
import { useAuthStore } from '../store/authStore'

const { Title, Text } = Typography

const DashboardPage = () => {
  const [stats, setStats] = useState(null)
  const [knowledgeBases, setKnowledgeBases] = useState([])
  const [loading, setLoading] = useState(true)
  const { user } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const [statsRes, kbRes] = await Promise.all([
        userService.getStats(),
        knowledgeBaseService.list()
      ])
      setStats(statsRes.data)
      setKnowledgeBases(kbRes.data)
    } catch (error) {
      console.error('Failed to load dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    )
  }

  const accuracyRate = stats?.accuracy_rate ? (stats.accuracy_rate * 100).toFixed(1) : 0

  return (
    <div>
      <Title level={3} style={{ marginBottom: 24 }}>
        Welcome, {user?.username || 'User'}!
      </Title>

      {/* Statistics Cards */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Total Questions"
              value={stats?.total_questions_answered || 0}
              prefix={<BookOutlined style={{ color: '#1890ff' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Correct Answers"
              value={stats?.correct_answers || 0}
              prefix={<CheckCircleOutlined style={{ color: '#52c41a' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Error Records"
              value={stats?.total_errors || 0}
              prefix={<CloseCircleOutlined style={{ color: '#ff4d4f' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Study Time"
              value={stats?.study_time_minutes || 0}
              suffix="min"
              prefix={<FireOutlined style={{ color: '#faad14' }} />}
            />
          </Card>
        </Col>
      </Row>

      {/* Progress and Knowledge Bases */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="Learning Progress">
            <div style={{ textAlign: 'center', marginBottom: 24 }}>
              <Progress
                type="circle"
                percent={parseFloat(accuracyRate)}
                format={(percent) => `${percent}%`}
                strokeColor={{
                  '0%': '#108ee9',
                  '100%': '#87d068',
                }}
                size={160}
              />
              <div style={{ marginTop: 16 }}>
                <Text type="secondary">Overall Accuracy Rate</Text>
              </div>
            </div>

            <Row gutter={16}>
              <Col span={12}>
                <Card size="small" style={{ textAlign: 'center' }}>
                  <Statistic
                    title="Mastered"
                    value={stats?.mastered_errors || 0}
                    valueStyle={{ color: '#52c41a' }}
                  />
                </Card>
              </Col>
              <Col span={12}>
                <Card size="small" style={{ textAlign: 'center' }}>
                  <Statistic
                    title="Need Review"
                    value={(stats?.total_errors || 0) - (stats?.mastered_errors || 0)}
                    valueStyle={{ color: '#faad14' }}
                  />
                </Card>
              </Col>
            </Row>
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card
            title="My Knowledge Bases"
            extra={
              <a onClick={() => navigate('/knowledge-bases')}>View All</a>
            }
          >
            {knowledgeBases.length === 0 ? (
              <div style={{ textAlign: 'center', padding: 40 }}>
                <BookOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />
                <div style={{ marginTop: 16 }}>
                  <Text type="secondary">No knowledge bases yet</Text>
                </div>
                <a onClick={() => navigate('/knowledge-bases')} style={{ marginTop: 8, display: 'block' }}>
                  Create your first knowledge base
                </a>
              </div>
            ) : (
              <List
                itemLayout="horizontal"
                dataSource={knowledgeBases.slice(0, 5)}
                renderItem={(item) => (
                  <List.Item
                    style={{ cursor: 'pointer' }}
                    onClick={() => navigate(`/knowledge-base/${item.id}`)}
                  >
                    <List.Item.Meta
                      avatar={<BookOutlined style={{ fontSize: 24, color: '#1890ff' }} />}
                      title={item.name}
                      description={
                        <span>
                          {item.total_documents} documents
                          {item.is_indexed && (
                            <Tag color="green" style={{ marginLeft: 8 }}>Indexed</Tag>
                          )}
                        </span>
                      }
                    />
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default DashboardPage
