#!/bin/bash

echo "=== Testing Authentication Flow ==="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test 1: Health Check
echo -e "${YELLOW}1. Testing Backend Health...${NC}"
HEALTH=$(curl -s http://localhost:8000/health)
if echo "$HEALTH" | grep -q "healthy"; then
    echo -e "${GREEN}✓ Backend is healthy${NC}"
    echo "$HEALTH" | jq .
else
    echo -e "${RED}✗ Backend health check failed${NC}"
    exit 1
fi
echo ""

# Test 2: Register (if needed)
echo -e "${YELLOW}2. Registering test user (if doesn't exist)...${NC}"
REGISTER_RESPONSE=$(curl -s -X POST http://localhost/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "testpass123"
  }')

if echo "$REGISTER_RESPONSE" | grep -q "email"; then
    echo -e "${GREEN}✓ User registered successfully${NC}"
elif echo "$REGISTER_RESPONSE" | grep -q "already"; then
    echo -e "${YELLOW}⚠ User already exists (OK)${NC}"
else
    echo -e "${YELLOW}⚠ Registration response: $REGISTER_RESPONSE${NC}"
fi
echo ""

# Test 3: Login
echo -e "${YELLOW}3. Testing Login...${NC}"
LOGIN_RESPONSE=$(curl -s -X POST http://localhost/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test@example.com&password=testpass123")

TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r '.access_token')
if [ "$TOKEN" != "null" ] && [ ! -z "$TOKEN" ]; then
    echo -e "${GREEN}✓ Login successful${NC}"
    echo "Token (first 50 chars): ${TOKEN:0:50}..."
else
    echo -e "${RED}✗ Login failed${NC}"
    echo "Response: $LOGIN_RESPONSE"
    exit 1
fi
echo ""

# Test 4: Get user info (authenticated request)
echo -e "${YELLOW}4. Testing Authenticated Request (/auth/me)...${NC}"
ME_RESPONSE=$(curl -s -X GET http://localhost/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN")

if echo "$ME_RESPONSE" | jq -e '.email' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Authenticated request successful${NC}"
    echo "$ME_RESPONSE" | jq '{email, username}'
else
    echo -e "${RED}✗ Authenticated request failed${NC}"
    echo "Response: $ME_RESPONSE"
    exit 1
fi
echo ""

# Test 5: List knowledge bases (authenticated)
echo -e "${YELLOW}5. Testing Knowledge Base List (authenticated)...${NC}"
KB_RESPONSE=$(curl -s -X GET http://localhost/api/v1/upload/knowledge-bases \
  -H "Authorization: Bearer $TOKEN")

if echo "$KB_RESPONSE" | jq -e 'type' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Knowledge base list request successful${NC}"
    KB_COUNT=$(echo "$KB_RESPONSE" | jq 'length')
    echo "Number of knowledge bases: $KB_COUNT"
else
    echo -e "${RED}✗ Knowledge base list failed${NC}"
    echo "Response: $KB_RESPONSE"
    exit 1
fi
echo ""

echo -e "${GREEN}=== All Authentication Tests Passed! ===${NC}"
echo ""
echo "To test in browser:"
echo "1. Clear browser cache (Ctrl+Shift+Delete)"
echo "2. Open browser console (F12)"
echo "3. Login with: test@example.com / testpass123"
echo "4. Check console logs for '[API] Added Authorization header'"
echo "5. Upload a PDF file and check Network tab for Authorization header"
