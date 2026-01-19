import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card, Button, Modal, Form, Input, List, Tag, Space, Empty,
  message, Spin, Popconfirm, Typography
} from 'antd'
import {
  PlusOutlined, BookOutlined, DeleteOutlined, FolderOpenOutlined
} from '@ant-design/icons'
import { knowledgeBaseService } from '../services/knowledgeService'
import { useKnowledgeBaseStore } from '../store/appStore'

const { Title, Text } = Typography
const { TextArea } = Input

const KnowledgeBasePage = () => {
  const [loading, setLoading] = useState(true)
  const [modalVisible, setModalVisible] = useState(false)
  const [creating, setCreating] = useState(false)
  const [form] = Form.useForm()
  const navigate = useNavigate()

  const { knowledgeBases, setKnowledgeBases, addKnowledgeBase, removeKnowledgeBase } = useKnowledgeBaseStore()

  useEffect(() => {
    loadKnowledgeBases()
  }, [])

  const loadKnowledgeBases = async () => {
    try {
      const response = await knowledgeBaseService.list()
      setKnowledgeBases(response.data)
    } catch (error) {
      message.error('Failed to load knowledge bases')
    } finally {
      setLoading(false)
    }
  }

  const handleCreate = async (values) => {
    setCreating(true)
    try {
      const response = await knowledgeBaseService.create(values)
      addKnowledgeBase({
        id: response.data.id,
        name: values.name,
        description: values.description,
        total_documents: 0,
        is_indexed: false
      })
      message.success('Knowledge base created successfully')
      setModalVisible(false)
      form.resetFields()
    } catch (error) {
      message.error(error.response?.data?.detail || 'Failed to create knowledge base')
    } finally {
      setCreating(false)
    }
  }

  const handleDelete = async (id) => {
    try {
      await knowledgeBaseService.delete(id)
      removeKnowledgeBase(id)
      message.success('Knowledge base deleted')
    } catch (error) {
      message.error('Failed to delete knowledge base')
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    )
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={3} style={{ margin: 0 }}>Knowledge Bases</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalVisible(true)}>
          Create New
        </Button>
      </div>

      {knowledgeBases.length === 0 ? (
        <Card>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="No knowledge bases yet"
          >
            <Button type="primary" onClick={() => setModalVisible(true)}>
              Create Your First Knowledge Base
            </Button>
          </Empty>
        </Card>
      ) : (
        <List
          grid={{ gutter: 16, xs: 1, sm: 2, md: 2, lg: 3, xl: 4 }}
          dataSource={knowledgeBases}
          renderItem={(item) => (
            <List.Item>
              <Card
                hoverable
                actions={[
                  <FolderOpenOutlined
                    key="open"
                    onClick={() => navigate(`/knowledge-base/${item.id}`)}
                  />,
                  <Popconfirm
                    title="Delete this knowledge base?"
                    description="All documents and data will be permanently deleted."
                    onConfirm={() => handleDelete(item.id)}
                    okText="Delete"
                    okButtonProps={{ danger: true }}
                  >
                    <DeleteOutlined key="delete" style={{ color: '#ff4d4f' }} />
                  </Popconfirm>
                ]}
              >
                <Card.Meta
                  avatar={<BookOutlined style={{ fontSize: 32, color: '#1890ff' }} />}
                  title={item.name}
                  description={
                    <Space direction="vertical" size="small">
                      <Text type="secondary" ellipsis>
                        {item.description || 'No description'}
                      </Text>
                      <Space>
                        <Tag>{item.total_documents || 0} documents</Tag>
                        {item.is_indexed ? (
                          <Tag color="green">Indexed</Tag>
                        ) : (
                          <Tag color="orange">Not indexed</Tag>
                        )}
                      </Space>
                    </Space>
                  }
                />
              </Card>
            </List.Item>
          )}
        />
      )}

      {/* Create Modal */}
      <Modal
        title="Create Knowledge Base"
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item
            name="name"
            label="Name"
            rules={[{ required: true, message: 'Please enter a name' }]}
          >
            <Input placeholder="Enter knowledge base name" />
          </Form.Item>

          <Form.Item name="description" label="Description">
            <TextArea rows={3} placeholder="Enter description (optional)" />
          </Form.Item>

          <Form.Item name="category" label="Category">
            <Input placeholder="e.g., Mathematics, Programming" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button onClick={() => setModalVisible(false)}>Cancel</Button>
              <Button type="primary" htmlType="submit" loading={creating}>
                Create
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default KnowledgeBasePage
