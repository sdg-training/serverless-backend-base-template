# 📘 Business Logic Backend — SAM Project for AgentCore Access

This repository contains the serverless business logic backend for the **AI-Powered Restaurant Booking Capstone**. It deploys a Lambda function behind API Gateway that proxies requests to the Bedrock AgentCore agent.

This project is used across two parts of the capstone:
- **Part 1:** Deploy the baseline SAM project and connect it to the deployed agent
- **Part 2:** Extend the SAM template with DynamoDB, Cognito, Amplify, and additional Lambda functions

---

## 🎯 Purpose

This backend serves as the access layer between the frontend application and the AgentCore agent. It:

- Exposes REST API endpoints via API Gateway
- Receives user prompts and forwards them to the AgentCore runtime
- Handles authentication and user context
- Manages business data (orders, reservations) in Part 2

---

## 🧱 Architecture

### Part 1 — Baseline

```text
Client (curl / Postman)
  → API Gateway (POST /test-agent)
    → Lambda (agent_access_handler)
      → SSM Parameter Store (get Agent Runtime ARN)
      → Bedrock AgentCore (invoke_agent_runtime)
        → Strands Agent → response
```

### Part 2 — Extended

```text
User → Frontend (Amplify)
  → Cognito (Sign Up / Sign In)
  → API Gateway (Cognito Authorizer)
    → Lambda Functions
      → AgentCore Runtime (agent invocation)
      → DynamoDB (orders, reservations)
```

---

## 📦 Project Structure

```
.
├── agent_test/
│   └── app.py               # Lambda handler — proxies to AgentCore
├── template.yaml             # SAM template — API Gateway, Lambda, IAM
├── samconfig.toml            # SAM deployment configuration
├── __init__.py
└── README.md
```

---

## 🧩 Component Breakdown

### SAM Template — `template.yaml`

Defines the serverless resources:

| Resource | Purpose |
|----------|---------|
| `AgentCoreTestApi` | API Gateway exposing REST endpoints |
| `StrandServerFunction` | Lambda function that invokes the AgentCore agent |
| IAM Policies | Permissions for Bedrock, AgentCore, SSM |

### Lambda Handler — `agent_test/app.py`

The handler:

1. Receives a POST request with `prompt`, `user_id`, and `session_id`
2. Retrieves the Agent Runtime ARN from SSM Parameter Store (`/agents/lab1agent_main/agentRuntimeArn`)
3. Generates a deterministic `runtimeSessionId` by hashing `user_id:session_id`
4. Calls `invoke_agent_runtime()` on the Bedrock AgentCore client
5. Strips `<thinking>` tags from the response
6. Returns the clean answer

---

## 🚀 Part 1 — Deploy the Baseline Backend

### Prerequisites

- AWS CLI configured with credentials for your AWS account
- AWS SAM CLI installed ([Install guide](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install.html))
- Python 3.12+
- The AgentCore agent from the agent repository must be deployed first (Part 1A)

### Step 1: Update the Agent Reference

The Lambda function retrieves the Agent Runtime ARN from SSM Parameter Store. Ensure the SSM parameter `/agents/lab1agent_main/agentRuntimeArn` exists in your account with the correct ARN from your deployed agent.

You can set it manually if needed:

```bash
aws ssm put-parameter \
  --name "/agents/lab1agent_main/agentRuntimeArn" \
  --value "<YOUR_AGENT_RUNTIME_ARN>" \
  --type String \
  --overwrite \
  --region <YOUR_AWS_REGION>
```

Also verify the region in `agent_test/app.py` matches your deployment region.

### Step 2: Build the SAM Project

```bash
sam build
```

### Step 3: Deploy

Deploy using ci/cd github actions pipeline

Follow the prompts:
- **Stack Name:** `agentcore-access-lab` (or your preferred name)
- **AWS Region:** same region as your AgentCore agent
- **Confirm changes before deploy:** Yes
- **Allow SAM CLI IAM role creation:** Yes
- **Save arguments to samconfig.toml:** Yes

### Step 4: Test the Endpoint

After deployment, SAM outputs the API Gateway endpoint URL. Test it:

```bash
curl -X POST https://<API_ID>.execute-api.<REGION>.amazonaws.com/Prod/test-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Hello, what can you do?",
    "user_id": "user-001",
    "session_id": "session-001"
  }'
```

You should receive a JSON response with the agent's answer.

### Step 5: Verify End-to-End Flow

- Check **CloudWatch Logs** for the Lambda function to see request/response details
- Confirm the agent is being invoked by checking the AgentCore Console
- Test with different prompts to verify tool usage and memory

---

## 🔧 Part 2 — Extend for Restaurant Booking Application

In Part 2, you will extend this SAM project to support the full restaurant booking application.

### SAM Template Extensions

Add the following resources to `template.yaml`:

1. **DynamoDB Tables**
   - Orders table (user orders with items, status, timestamps)
   - Reservations table (table bookings with date, time, party size)

2. **Cognito User Pool**
   - Email/password authentication
   - User pool client for the frontend application

3. **Cognito Authorizer**
   - Secure API Gateway endpoints with JWT validation

4. **AWS Amplify**
   - Hosting resource for the frontend application
   - Frontend code lives in a separate repository but deploys to this Amplify resource

5. **Additional Lambda Functions** (as needed)
   - Functions for business logic that doesn't go through the agent
   - Any supporting endpoints for the frontend

### Authentication Flow

```text
User → Frontend → Cognito (sign in) → JWT token
  → API Gateway (Cognito Authorizer validates JWT)
    → Lambda → AgentCore (pass user identity as actorId)
```

The agent can be configured to accept JWT bearer tokens from the Cognito user pool. User identity should flow from the frontend through the backend to the agent.

### Key Considerations

- The frontend application code lives in its own repository but deploys to the Amplify resource defined here
- DynamoDB tables defined here are accessed by the agent's custom tools (in the agent repository)
- Keep infrastructure and business logic in this project — AI logic belongs in the agent repository
- The RAG knowledge base is a separate project — do not include it here

