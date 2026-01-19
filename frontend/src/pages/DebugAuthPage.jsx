import { useState, useEffect } from 'react'
import { Card, Button, Alert, Descriptions, Space, Typography } from 'antd'
import { useAuthStore } from '../store/authStore'
import api from '../services/api'

const { Title, Paragraph, Text } = Typography

const DebugAuthPage = () => {
  const { user, token, isAuthenticated } = useAuthStore()
  const [testResult, setTestResult] = useState(null)
  const [localStorage, setLocalStorage] = useState(null)

  useEffect(() => {
    // Read localStorage
    const storage = window.localStorage.getItem('auth-storage')
    if (storage) {
      try {
        setLocalStorage(JSON.parse(storage))
      } catch (e) {
        setLocalStorage({ error: e.message })
      }
    }
  }, [])

  const testAuthRequest = async () => {
    try {
      console.log('Testing authenticated request...')
      const response = await api.get('/auth/me')
      setTestResult({
        success: true,
        data: response.data
      })
    } catch (error) {
      setTestResult({
        success: false,
        error: error.response?.data || error.message
      })
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <Title level={2}>🔍 Authentication Debug Page</Title>

      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Auth Store Status */}
        <Card title="📦 Zustand Auth Store">
          <Descriptions column={1} bordered>
            <Descriptions.Item label="Authenticated">
              {isAuthenticated ? <Text type="success">✓ Yes</Text> : <Text type="danger">✗ No</Text>}
            </Descriptions.Item>
            <Descriptions.Item label="User">
              {user ? user.email : 'None'}
            </Descriptions.Item>
            <Descriptions.Item label="Token (first 50 chars)">
              {token ? <Text code>{token.substring(0, 50)}...</Text> : 'None'}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {/* LocalStorage */}
        <Card title="💾 LocalStorage (auth-storage)">
          <pre style={{ background: '#f5f5f5', padding: 12, borderRadius: 4, overflow: 'auto' }}>
            {localStorage ? JSON.stringify(localStorage, null, 2) : 'No data'}
          </pre>
        </Card>

        {/* API Test */}
        <Card title="🧪 API Authentication Test">
          <Space direction="vertical" style={{ width: '100%' }}>
            <Button type="primary" onClick={testAuthRequest}>
              Test API Request (GET /auth/me)
            </Button>

            {testResult && (
              testResult.success ? (
                <Alert
                  type="success"
                  message="✓ Authentication Working!"
                  description={
                    <pre style={{ margin: 0 }}>
                      {JSON.stringify(testResult.data, null, 2)}
                    </pre>
                  }
                />
              ) : (
                <Alert
                  type="error"
                  message="✗ Authentication Failed"
                  description={
                    <pre style={{ margin: 0 }}>
                      {JSON.stringify(testResult.error, null, 2)}
                    </pre>
                  }
                />
              )
            )}
          </Space>
        </Card>

        {/* Instructions */}
        <Card title="📝 How to Debug">
          <Paragraph>
            <ol>
              <li><strong>Open Browser Console (F12)</strong> - Look for <Text code>[API]</Text> log messages</li>
              <li><strong>Check Network Tab</strong> - Verify Authorization header is present in API requests</li>
              <li><strong>Test Upload</strong> - Try uploading a PDF file to a knowledge base</li>
              <li>
                <strong>Expected in Network:</strong>
                <pre style={{ background: '#f5f5f5', padding: 8, marginTop: 8 }}>
                  Request Headers:{'\n'}
                  Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
                </pre>
              </li>
            </ol>
          </Paragraph>
        </Card>

        {/* Console Logs Help */}
        <Card title="🔍 Console Log Messages">
          <Paragraph>
            Look for these messages in browser console:
          </Paragraph>
          <ul>
            <li><Text code>[API] Added Authorization header to request: /api/v1/...</Text> - ✓ Good</li>
            <li><Text code>[API] No token found in auth storage</Text> - ✗ Need to login</li>
            <li><Text code>[API] No auth-storage found in localStorage</Text> - ✗ Need to login</li>
            <li><Text code>[API] Response error: ... 401 ...</Text> - ✗ Token invalid or expired</li>
          </ul>
        </Card>
      </Space>
    </div>
  )
}

export default DebugAuthPage
