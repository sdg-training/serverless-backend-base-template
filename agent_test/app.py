import json
import hashlib
import boto3
import os, re
from datetime import datetime

# AgentCore client
client = boto3.client(
    "bedrock-agentcore",
    region_name="eu-central-1"
)

# store in environment variables
AGENT_RUNTIME_ARN = "arn:aws:bedrock-agentcore:eu-central-1:495599740165:runtime/main-dqEZrd8fWX"
QUALIFIER = "DEFAULT"  # optional

# get agent arn from ssm parameter store
ssm = boto3.client('ssm')

get_agent_arn = ssm.get_parameter(Name="/agents/lab1agent_main/agentRuntimeArn")
agent_arn = get_agent_arn["Parameter"]["Value"]


def make_runtime_session_id(user_id: str, session_id: str) -> str:
    """
    Deterministically generate a 33+ char runtimeSessionId.
    MicroVM lifecycle only — safe to regenerate.
    """
    raw = f"{user_id}:{session_id}"
    digest = hashlib.sha256(raw.encode()).hexdigest()
    return f"rt-{digest}"[:64]  # safe length


def agent_access_handler(event, context):
    try:
        # Parse incoming request
        body = json.loads(event.get("body", "{}"))
        print("Received request body:", body)

        # Validate required fields
        prompt = body.get("prompt")
        user_id = body.get("user_id")
        session_id = body.get("session_id")

        if not prompt or not user_id or not session_id:
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "error": "prompt, user_id, and sessionId are required"
                })
            }

        # Compute runtime session ID
        runtime_session_id = make_runtime_session_id(user_id, session_id)

        # Payload sent to AgentCore runtime
        runtime_payload = {
            "prompt": prompt,
            "actorId": user_id,   
            "sessionId": session_id  
        }

        response = client.invoke_agent_runtime(
            agentRuntimeArn=agent_arn,
            runtimeSessionId=runtime_session_id,
            payload=json.dumps(runtime_payload),
            qualifier=QUALIFIER
        )

        response_body = response["response"].read()
        # raw_text = response.message["content"][0]["text"]
        # print("Raw response from AgentCore runtime:", raw_text)

        response_data = json.loads(response_body)
        print("Parsed response data:", response_data)

        response_text = response_data.get("result", {}).get("content", [{}])[0].get("text", "")

        final_answer = re.sub(
            r"<thinking>.*?</thinking>",
            "",
            response_text,
            flags=re.DOTALL
        ).strip()

        return {
            "statusCode": 200,
            "body": json.dumps({
                "answer": final_answer, 
            }, 
            ensure_ascii=False
            )
        }

        # print("Final answer after post-processing:", final_answer)

        # return {
        #     "statusCode": 200,
        #     "body": json.dumps({"answer": final_answer}, ensure_ascii=False)
        # }


    except Exception as e:
        print("Invocation error:", str(e))
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "Failed to invoke agent"
            })
        }
