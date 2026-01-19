// import { useEffect, useState } from 'react'
// import { useParams, useNavigate } from 'react-router-dom'
// import {
//   Card, Row, Col, Button, Upload, List, Tag, Progress, Space,
//   Typography, Spin, message, Tabs, Statistic
// } from 'antd'
// import {
//   UploadOutlined, FileTextOutlined, QuestionCircleOutlined,
//   BugOutlined, NodeIndexOutlined, MessageOutlined, CodeOutlined,
//   DeleteOutlined, ReloadOutlined
// } from '@ant-design/icons'
// import { knowledgeBaseService } from '../services/knowledgeService'
// import { useKnowledgeBaseStore } from '../store/appStore'

// const { Title, Text } = Typography

// const KnowledgeBaseDetailPage = () => {
//   const { id } = useParams()
//   const navigate = useNavigate()
//   const [loading, setLoading] = useState(true)
//   const [uploading, setUploading] = useState(false)
//   const [uploadProgress, setUploadProgress] = useState(0)

//   const { currentKnowledgeBase, setCurrentKnowledgeBase, updateKnowledgeBase } = useKnowledgeBaseStore()

//   useEffect(() => {
//     loadKnowledgeBase()
//   }, [id])

//   const loadKnowledgeBase = async () => {
//     try {
//       const response = await knowledgeBaseService.get(id)
//       setCurrentKnowledgeBase(response.data)
//     } catch (error) {
//       message.error('Failed to load knowledge base')
//       navigate('/knowledge-bases')
//     } finally {
//       setLoading(false)
//     }
//   }

//   const handleUpload = async (file) => {
//     setUploading(true)
//     setUploadProgress(0)

//     try {
//       await knowledgeBaseService.uploadDocument(id, file, (progress) => {
//         setUploadProgress(progress)
//       })
//       message.success('Document uploaded successfully')
//       loadKnowledgeBase() // Reload to get updated document list
//     } catch (error) {
//       message.error(error.response?.data?.detail || 'Upload failed')
//     } finally {
//       setUploading(false)
//       setUploadProgress(0)
//     }

//     return false // Prevent default upload behavior
//   }

//   const handleDeleteDocument = async (docId) => {
//     try {
//       await knowledgeBaseService.deleteDocument(docId)
//       message.success('Document deleted')
//       loadKnowledgeBase()
//     } catch (error) {
//       message.error('Failed to delete document')
//     }
//   }

//   const getStatusColor = (status) => {
//     const colors = {
//       completed: 'green',
//       processing: 'blue',
//       uploading: 'orange',
//       failed: 'red'
//     }
//     return colors[status] || 'default'
//   }

//   if (loading) {
//     return (
//       <div style={{ textAlign: 'center', padding: 50 }}>
//         <Spin size="large" />
//       </div>
//     )
//   }

//   const kb = currentKnowledgeBase

//   const actionCards = [
//     {
//       title: 'Quiz',
//       icon: <QuestionCircleOutlined style={{ fontSize: 32, color: '#1890ff' }} />,
//       description: 'Generate questions and test yourself',
//       onClick: () => navigate(`/questions/${id}`)
//     },
//     {
//       title: 'Code Practice',
//       icon: <CodeOutlined style={{ fontSize: 32, color: '#722ed1' }} />,
//       description: 'Practice coding questions',
//       onClick: () => navigate(`/code/${id}`)
//     },
//     {
//       title: 'Error Book',
//       icon: <BugOutlined style={{ fontSize: 32, color: '#ff4d4f' }} />,
//       description: 'Review your mistakes',
//       onClick: () => navigate(`/errorbook/${id}`)
//     },
//     {
//       title: 'Knowledge Graph',
//       icon: <NodeIndexOutlined style={{ fontSize: 32, color: '#52c41a' }} />,
//       description: 'View knowledge structure',
//       onClick: () => navigate(`/knowledge-graph/${id}`)
//     },
//     {
//       title: 'Q&A',
//       icon: <MessageOutlined style={{ fontSize: 32, color: '#faad14' }} />,
//       description: 'Chat with AI assistant',
//       onClick: () => navigate(`/chat/${id}`)
//     }
//   ]

//   return (
//     <div>
//       {/* Header */}
//       <Card style={{ marginBottom: 24 }}>
//         <Row gutter={24} align="middle">
//           <Col flex="auto">
//             <Title level={3} style={{ marginBottom: 8 }}>{kb?.name}</Title>
//             <Text type="secondary">{kb?.description || 'No description'}</Text>
//           </Col>
//           <Col>
//             <Space>
//               <Statistic title="Documents" value={kb?.total_documents || 0} />
//               <Statistic title="Chunks" value={kb?.total_chunks || 0} />
//             </Space>
//           </Col>
//         </Row>
//       </Card>

//       <Row gutter={24}>
//         {/* Left: Documents */}
//         <Col xs={24} lg={12}>
//           <Card
//             title="Documents"
//             extra={
//               <Upload
//                 beforeUpload={handleUpload}
//                 showUploadList={false}
//                 accept=".pdf,.txt,.docx,.doc,.png,.jpg,.jpeg"
//               >
//                 <Button icon={<UploadOutlined />} loading={uploading}>
//                   Upload
//                 </Button>
//               </Upload>
//             }
//           >
//             {uploading && (
//               <div style={{ marginBottom: 16 }}>
//                 <Text>Uploading...</Text>
//                 <Progress percent={uploadProgress} size="small" />
//               </div>
//             )}

//             <List
//               dataSource={kb?.documents || []}
//               locale={{ emptyText: 'No documents uploaded yet' }}
//               renderItem={(doc) => (
//                 <List.Item
//                   actions={[
//                     <Button
//                       type="text"
//                       danger
//                       icon={<DeleteOutlined />}
//                       onClick={() => handleDeleteDocument(doc.id)}
//                     />
//                   ]}
//                 >
//                   <List.Item.Meta
//                     avatar={<FileTextOutlined style={{ fontSize: 24 }} />}
//                     title={doc.filename}
//                     description={
//                       <Space>
//                         <Tag color={getStatusColor(doc.status)}>{doc.status}</Tag>
//                         {doc.page_count && <Text type="secondary">{doc.page_count} pages</Text>}
//                       </Space>
//                     }
//                   />
//                 </List.Item>
//               )}
//             />
//           </Card>
//         </Col>

//         {/* Right: Actions */}
//         <Col xs={24} lg={12}>
//           <Card title="Learning Tools">
//             <Row gutter={[16, 16]}>
//               {actionCards.map((card, index) => (
//                 <Col xs={12} key={index}>
//                   <Card
//                     hoverable
//                     onClick={card.onClick}
//                     style={{ textAlign: 'center' }}
//                     bodyStyle={{ padding: 16 }}
//                   >
//                     {card.icon}
//                     <Title level={5} style={{ marginTop: 8, marginBottom: 4 }}>
//                       {card.title}
//                     </Title>
//                     <Text type="secondary" style={{ fontSize: 12 }}>
//                       {card.description}
//                     </Text>
//                   </Card>
//                 </Col>
//               ))}
//             </Row>

//             {!kb?.is_indexed && (
//               <div style={{ marginTop: 16, textAlign: 'center' }}>
//                 <Text type="warning">
//                   Upload documents to enable learning features
//                 </Text>
//               </div>
//             )}
//           </Card>
//         </Col>
//       </Row>
//     </div>
//   )
// }

// export default KnowledgeBaseDetailPage
import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Card, Row, Col, Button, Upload, List, Tag, Progress, Space,
  Typography, Spin, message, Statistic
} from 'antd'
import {
  UploadOutlined, FileTextOutlined, QuestionCircleOutlined,
  BugOutlined, NodeIndexOutlined, MessageOutlined, CodeOutlined,
  DeleteOutlined, ReloadOutlined, SyncOutlined
} from '@ant-design/icons'
import { knowledgeBaseService } from '../services/knowledgeService'
import { useKnowledgeBaseStore } from '../store/appStore'

const { Title, Text } = Typography

const KnowledgeBaseDetailPage = () => {
  const { id } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [refreshing, setRefreshing] = useState(false)
  const pollingRef = useRef(null)

  const { currentKnowledgeBase, setCurrentKnowledgeBase, updateKnowledgeBase } = useKnowledgeBaseStore()

  useEffect(() => {
    loadKnowledgeBase()
    
    return () => {
      // Cleanup polling on unmount
      if (pollingRef.current) {
        clearInterval(pollingRef.current)
      }
    }
  }, [id])

  // Start polling when there are processing documents
  useEffect(() => {
    const hasProcessingDocs = currentKnowledgeBase?.documents?.some(
      doc => doc.status === 'uploading' || doc.status === 'processing'
    )

    if (hasProcessingDocs) {
      startPolling()
    } else {
      stopPolling()
    }

    return () => stopPolling()
  }, [currentKnowledgeBase?.documents])

  const startPolling = () => {
    if (pollingRef.current) return
    
    pollingRef.current = setInterval(() => {
      loadKnowledgeBase(true)
    }, 3000) // Poll every 3 seconds
  }

  const stopPolling = () => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current)
      pollingRef.current = null
    }
  }

  const loadKnowledgeBase = async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const response = await knowledgeBaseService.get(id)
      setCurrentKnowledgeBase(response.data)
    } catch (error) {
      if (!silent) {
        message.error('Failed to load knowledge base')
        navigate('/knowledge-bases')
      }
    } finally {
      if (!silent) setLoading(false)
    }
  }

  const handleRefresh = async () => {
    setRefreshing(true)
    await loadKnowledgeBase()
    setRefreshing(false)
    message.success('Refreshed')
  }

  const handleUpload = async (file) => {
    setUploading(true)
    setUploadProgress(0)

    try {
      const response = await knowledgeBaseService.uploadDocument(id, file, (progress) => {
        setUploadProgress(progress)
      })
      message.success('Document uploaded, processing started...')
      
      // Reload to get updated document list
      await loadKnowledgeBase()
      
      // Start polling for status updates
      startPolling()
    } catch (error) {
      message.error(error.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
      setUploadProgress(0)
    }

    return false
  }

  const handleDeleteDocument = async (docId) => {
    try {
      await knowledgeBaseService.deleteDocument(docId)
      message.success('Document deleted')
      loadKnowledgeBase()
    } catch (error) {
      message.error('Failed to delete document')
    }
  }

  const getStatusColor = (status) => {
    const colors = {
      completed: 'green',
      processing: 'blue',
      uploading: 'orange',
      failed: 'red'
    }
    return colors[status] || 'default'
  }

  const getStatusIcon = (status) => {
    if (status === 'processing' || status === 'uploading') {
      return <SyncOutlined spin />
    }
    return null
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    )
  }

  const kb = currentKnowledgeBase

  const actionCards = [
    {
      title: 'Quiz',
      icon: <QuestionCircleOutlined style={{ fontSize: 32, color: '#1890ff' }} />,
      description: 'Generate questions and test yourself',
      onClick: () => navigate(`/questions/${id}`)
    },
    {
      title: 'Code Practice',
      icon: <CodeOutlined style={{ fontSize: 32, color: '#722ed1' }} />,
      description: 'Practice coding questions',
      onClick: () => navigate(`/code/${id}`)
    },
    {
      title: 'Error Book',
      icon: <BugOutlined style={{ fontSize: 32, color: '#ff4d4f' }} />,
      description: 'Review your mistakes',
      onClick: () => navigate(`/errorbook/${id}`)
    },
    {
      title: 'Knowledge Graph',
      icon: <NodeIndexOutlined style={{ fontSize: 32, color: '#52c41a' }} />,
      description: 'View knowledge structure',
      onClick: () => navigate(`/knowledge-graph/${id}`)
    },
    {
      title: 'Q&A',
      icon: <MessageOutlined style={{ fontSize: 32, color: '#faad14' }} />,
      description: 'Chat with AI assistant',
      onClick: () => navigate(`/chat/${id}`)
    }
  ]

  return (
    <div>
      {/* Header */}
      <Card style={{ marginBottom: 24 }}>
        <Row gutter={24} align="middle">
          <Col flex="auto">
            <Title level={3} style={{ marginBottom: 8 }}>{kb?.name}</Title>
            <Text type="secondary">{kb?.description || 'No description'}</Text>
          </Col>
          <Col>
            <Space>
              <Statistic title="Documents" value={kb?.total_documents || 0} />
              <Statistic title="Chunks" value={kb?.total_chunks || 0} />
              <Tag color={kb?.is_indexed ? 'green' : 'orange'}>
                {kb?.is_indexed ? 'Indexed' : 'Not Indexed'}
              </Tag>
            </Space>
          </Col>
        </Row>
      </Card>

      <Row gutter={24}>
        {/* Left: Documents */}
        <Col xs={24} lg={12}>
          <Card
            title="Documents"
            extra={
              <Space>
                <Button 
                  icon={<ReloadOutlined spin={refreshing} />} 
                  onClick={handleRefresh}
                  disabled={refreshing}
                >
                  Refresh
                </Button>
                <Upload
                  beforeUpload={handleUpload}
                  showUploadList={false}
                  accept=".pdf,.txt,.docx,.doc,.png,.jpg,.jpeg"
                  disabled={uploading}
                >
                  <Button icon={<UploadOutlined />} loading={uploading} type="primary">
                    Upload
                  </Button>
                </Upload>
              </Space>
            }
          >
            {uploading && (
              <div style={{ marginBottom: 16 }}>
                <Text>Uploading...</Text>
                <Progress percent={uploadProgress} size="small" />
              </div>
            )}

            <List
              dataSource={kb?.documents || []}
              locale={{ emptyText: 'No documents uploaded yet. Upload a PDF, TXT, DOCX, or image file to get started.' }}
              renderItem={(doc) => (
                <List.Item
                  actions={[
                    <Button
                      type="text"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={() => handleDeleteDocument(doc.id)}
                      disabled={doc.status === 'processing' || doc.status === 'uploading'}
                    />
                  ]}
                >
                  <List.Item.Meta
                    avatar={<FileTextOutlined style={{ fontSize: 24 }} />}
                    title={doc.filename}
                    description={
                      <Space>
                        <Tag 
                          color={getStatusColor(doc.status)} 
                          icon={getStatusIcon(doc.status)}
                        >
                          {doc.status}
                        </Tag>
                        {doc.page_count && <Text type="secondary">{doc.page_count} pages</Text>}
                        {doc.error_message && (
                          <Text type="danger" style={{ fontSize: 12 }}>{doc.error_message}</Text>
                        )}
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>

        {/* Right: Actions */}
        <Col xs={24} lg={12}>
          <Card title="Learning Tools">
            <Row gutter={[16, 16]}>
              {actionCards.map((card, index) => (
                <Col xs={12} key={index}>
                  <Card
                    hoverable
                    onClick={card.onClick}
                    style={{ textAlign: 'center' }}
                    bodyStyle={{ padding: 16 }}
                  >
                    {card.icon}
                    <Title level={5} style={{ marginTop: 8, marginBottom: 4 }}>
                      {card.title}
                    </Title>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      {card.description}
                    </Text>
                  </Card>
                </Col>
              ))}
            </Row>

            {!kb?.is_indexed && (
              <div style={{ marginTop: 16, textAlign: 'center' }}>
                <Text type="warning">
                  Upload documents to enable learning features
                </Text>
              </div>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default KnowledgeBaseDetailPage