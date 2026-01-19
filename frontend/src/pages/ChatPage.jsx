import { useEffect, useState, useRef } from 'react'
import { useParams, useLocation } from 'react-router-dom'
import {
  Card, Input, Button, List, Avatar, Typography, Spin, message,
  Space, Empty
} from 'antd'
import {
  SendOutlined, UserOutlined, RobotOutlined, DeleteOutlined,
  ReloadOutlined
} from '@ant-design/icons'
import ReactMarkdown from 'react-markdown'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { chatService } from '../services/knowledgeService'
import { useChatStore } from '../store/appStore'

const { Title, Text } = Typography
const { TextArea } = Input

const ChatPage = () => {
  const { kbId } = useParams()
  const location = useLocation()
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef(null)

  const {
    currentConversation, setCurrentConversation,
    messages, addMessage, clearMessages,
    setLoading: setChatLoading
  } = useChatStore()

  useEffect(() => {
    // Check if coming from answer analysis
    if (location.state?.conversationId) {
      loadConversation(location.state.conversationId)
    } else {
      clearMessages()
    }
  }, [kbId])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const loadConversation = async (convId) => {
    try {
      const response = await chatService.getConversation(convId)
      setCurrentConversation(response.data)
    } catch (error) {
      message.error('Failed to load conversation')
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSend = async () => {
    if (!input.trim()) return

    const userMessage = {
      role: 'user',
      content: input,
      timestamp: new Date().toISOString()
    }

    addMessage(userMessage)
    setInput('')
    setLoading(true)

    try {
      const response = await chatService.sendMessage({
        knowledge_base_id: kbId,
        message: input,
        conversation_id: currentConversation?.id
      })

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        timestamp: new Date().toISOString(),
        sources: response.data.sources
      }

      addMessage(assistantMessage)

      if (!currentConversation) {
        setCurrentConversation({
          id: response.data.conversation_id,
          messages: [...messages, userMessage, assistantMessage]
        })
      }
    } catch (error) {
      message.error('Failed to send message')
      // Remove the user message if send failed
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleNewChat = () => {
    clearMessages()
    setCurrentConversation(null)
  }

  const renderMessage = (msg, index) => {
    const isUser = msg.role === 'user'

    return (
      <div
        key={index}
        style={{
          display: 'flex',
          justifyContent: isUser ? 'flex-end' : 'flex-start',
          marginBottom: 16
        }}
      >
        {!isUser && (
          <Avatar
            icon={<RobotOutlined />}
            style={{ backgroundColor: '#52c41a', marginRight: 8 }}
          />
        )}

        <div
          className={`chat-message ${isUser ? 'chat-message-user' : 'chat-message-assistant'}`}
          style={{
            maxWidth: '80%',
            padding: '12px 16px',
            borderRadius: isUser ? '12px 12px 0 12px' : '12px 12px 12px 0',
            backgroundColor: isUser ? '#1890ff' : '#f5f5f5',
            color: isUser ? 'white' : '#333'
          }}
        >
          {isUser ? (
            <Text style={{ color: 'white' }}>{msg.content}</Text>
          ) : (
            <div className="markdown-content">
              <ReactMarkdown
                components={{
                  code({ node, inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '')
                    return !inline && match ? (
                      <SyntaxHighlighter
                        style={oneDark}
                        language={match[1]}
                        PreTag="div"
                        {...props}
                      >
                        {String(children).replace(/\n$/, '')}
                      </SyntaxHighlighter>
                    ) : (
                      <code className={className} {...props}>
                        {children}
                      </code>
                    )
                  }
                }}
              >
                {msg.content}
              </ReactMarkdown>

              {msg.sources?.length > 0 && (
                <div style={{ marginTop: 12, borderTop: '1px solid #e8e8e8', paddingTop: 8 }}>
                  <Text type="secondary" style={{ fontSize: 12 }}>Sources:</Text>
                  <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
                    {msg.sources.map((source, i) => (
                      <li key={i} style={{ fontSize: 12, color: '#666' }}>
                        {source.content?.substring(0, 100)}...
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>

        {isUser && (
          <Avatar
            icon={<UserOutlined />}
            style={{ backgroundColor: '#1890ff', marginLeft: 8 }}
          />
        )}
      </div>
    )
  }

  return (
    <div style={{ height: 'calc(100vh - 200px)', display: 'flex', flexDirection: 'column' }}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 16
      }}>
        <Title level={3} style={{ margin: 0 }}>Q&A Assistant</Title>
        <Button icon={<ReloadOutlined />} onClick={handleNewChat}>
          New Chat
        </Button>
      </div>

      <Card
        style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        bodyStyle={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          padding: 16,
          overflow: 'hidden'
        }}
      >
        {/* Messages Area */}
        <div style={{
          flex: 1,
          overflow: 'auto',
          paddingRight: 8,
          marginBottom: 16
        }}>
          {messages.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 40 }}>
              <RobotOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />
              <Title level={4} style={{ marginTop: 16, color: '#666' }}>
                Ask me anything about your knowledge base!
              </Title>
              <Text type="secondary">
                I can answer questions, explain concepts, and help you understand difficult topics.
              </Text>

              <div style={{ marginTop: 24 }}>
                <Text strong>Try asking:</Text>
                <ul style={{ textAlign: 'left', maxWidth: 400, margin: '16px auto' }}>
                  <li>"Explain the main concepts in this material"</li>
                  <li>"What are the key points I should remember?"</li>
                  <li>"Help me understand [specific topic]"</li>
                  <li>"Generate a summary of the content"</li>
                </ul>
              </div>
            </div>
          ) : (
            <>
              {messages.map((msg, index) => renderMessage(msg, index))}
              {loading && (
                <div style={{ display: 'flex', alignItems: 'center', marginBottom: 16 }}>
                  <Avatar
                    icon={<RobotOutlined />}
                    style={{ backgroundColor: '#52c41a', marginRight: 8 }}
                  />
                  <div style={{
                    padding: '12px 16px',
                    backgroundColor: '#f5f5f5',
                    borderRadius: '12px 12px 12px 0'
                  }}>
                    <Spin size="small" />
                    <Text type="secondary" style={{ marginLeft: 8 }}>Thinking...</Text>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input Area */}
        <div style={{
          borderTop: '1px solid #f0f0f0',
          paddingTop: 16,
          display: 'flex',
          gap: 8
        }}>
          <TextArea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your question..."
            autoSize={{ minRows: 1, maxRows: 4 }}
            disabled={loading}
            style={{ flex: 1 }}
          />
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={handleSend}
            loading={loading}
            style={{ alignSelf: 'flex-end' }}
          >
            Send
          </Button>
        </div>
      </Card>
    </div>
  )
}

export default ChatPage
