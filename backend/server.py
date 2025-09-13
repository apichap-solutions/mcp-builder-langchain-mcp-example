import asyncio
import logging
import os
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
langchain
# import nest_asyncio
# nest_asyncio.apply()

# MCP imports
from mcp import ClientSession
from mcp.client.sse import sse_client

# LangChain imports
from langchain_core.tools import StructuredTool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain.chat_models import init_chat_model
from langgraph.prebuilt import create_react_agent

# Pydantic
from pydantic import BaseModel, Field, create_model

import dotenv
dotenv.load_dotenv()


# ----------------------------
# MCP SSE Client
# ----------------------------
class MCPClientSSE:
    """Minimal persistent SSE MCP client."""
    def __init__(self, url: str, token: str, timeout: int = 60):
        self.url = url
        self.timeout = timeout
        self._ctx = None
        self._read = None
        self._write = None
        self.headers = {"OAUTH_2_0_BEARERTOKEN": f"Bearer {token}"}
        self.session: Optional[ClientSession] = None
        self._lock = asyncio.Lock()

    async def aconnect(self):
        if self.session is not None:
            return
        self._ctx = sse_client(url=self.url, timeout=self.timeout, headers=self.headers)
        self._read, self._write = await self._ctx.__aenter__()
        self.session = ClientSession(self._read, self._write)
        await self.session.__aenter__()
        await self.session.initialize()
        logging.info(f"Connected (SSE) to {self.url}")

    async def aclose(self):
        if self.session is not None:
            await self.session.__aexit__(None, None, None)
            self.session = None
        if self._ctx is not None:
            await self._ctx.__aexit__(None, None, None)
            self._ctx = None
        self._read, self._write = None, None

    async def list_tools(self):
        if not self.session:
            raise RuntimeError("MCP session not connected")
        return await self.session.list_tools()

    async def call_tool(self, name: str, arguments: Dict[str, Any]):
        if not self.session:
            raise RuntimeError("MCP session not connected")

        async with self._lock:
            # If the arguments are split into query/body
            if "query" in arguments or "body" in arguments:
                query = arguments.get("query", {})
                body = arguments.get("body", {})

                if query and body:
                    # Both present → pass both
                    payload = {"query": query, "body": body}
                elif body:
                    # Only body → send body directly
                    payload = body
                else:
                    # Only query → send query directly
                    payload = query
                return await self.session.call_tool(name, payload)

            # Flat dict fallback
            return await self.session.call_tool(name, arguments)

def mcp_result_to_text(result: Any) -> str:
    content = getattr(result, "content", None)
    if isinstance(content, list) and content:
        parts = []
        for item in content:
            ctype = getattr(item, "type", None)
            if ctype == "text":
                parts.append(getattr(item, "text", ""))
            else:
                parts.append(str(item))
        return "\n".join([p for p in parts if p])
    return str(result)


# ----------------------------
# JSON Schema → Pydantic Model
# ----------------------------
_type_map = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "object": dict,
    "array": list,
}

def _type_from_schema(s: Dict[str, Any]) -> Any:
    if not isinstance(s, dict):
        return Any
    if "type" in s:
        t = s["type"]
        if t == "array":
            inner = _type_from_schema(s.get("items", {}))
            return List[inner] if inner not in (Any, dict, list) else List[Any]
        return _type_map.get(t, Any)
    if "anyOf" in s or "oneOf" in s:
        return Any
    return Any


def pydantic_model_from_json_schema(name: str, schema: Optional[Dict[str, Any]]) -> type[BaseModel]:
    if not schema:
        return create_model(name, __base__=BaseModel, **{"data": (Dict[str, Any] | None, None)})

    props = schema.get("properties", {}) or {}
    required = set(schema.get("required", []) or [])

    fields: Dict[str, tuple] = {}
    for pname, pschema in props.items():
        ptype = _type_from_schema(pschema)
        desc = pschema.get("description", None)
        location = pschema.get("x-in", "body")  # default to body if not specified
        js_default = pschema.get("default", None)

        if pname in required:
            fields[pname] = (ptype, Field(..., description=desc, json_schema_extra={"location": location}))
        else:
            default = js_default if js_default is not None else None
            fields[pname] = (ptype | None, Field(default, description=desc, json_schema_extra={"location": location}))

    if not fields:
        fields["data"] = (Dict[str, Any] | None, None)

    return create_model(name, __base__=BaseModel, **fields)


async def build_langchain_tools_from_mcp(mcp: MCPClientSSE) -> List[StructuredTool]:
    resp = await mcp.list_tools()
    tool_list = getattr(resp, "tools", None) or resp

    tools: List[StructuredTool] = []
    for t in tool_list:
        name = getattr(t, "name", None) or getattr(t, "id", None) or (t.get("name") if isinstance(t, dict) else None)
        if not name:
            continue

        description = (
            getattr(t, "description", "")
            if hasattr(t, "description")
            else (t.get("description", "") if isinstance(t, dict) else "")
        )

        # Handle schema key variants
        input_schema = None
        for key in ("input_schema", "inputSchema"):
            if hasattr(t, key):
                input_schema = getattr(t, key)
                break
            if isinstance(t, dict) and key in t:
                input_schema = t[key]
                break

        ArgsModel = pydantic_model_from_json_schema(f"{name}_Args", input_schema)

        # IMPORTANT: bind both tool_name and args_model as defaults to avoid late-binding bugs
        async def _runner(*, tool_name=name, _args_model=ArgsModel, **kwargs) -> str:
            args = _args_model(**kwargs)
            arguments = args.model_dump(exclude_none=True)

            query_params, body = {}, {}
            for field_name, value in arguments.items():
                field = _args_model.model_fields[field_name]
                location = field.json_schema_extra.get("location", "body")
                if location == "query":
                    query_params[field_name] = value
                else:
                    body[field_name] = value

            result = await mcp.call_tool(tool_name, {"query": query_params, "body": body})
            return mcp_result_to_text(result)

        lc_tool = StructuredTool(
            name=name,
            description=description or f"MCP tool '{name}'",
            args_schema=ArgsModel,
            coroutine=_runner,
        )
        tools.append(lc_tool)

    return tools


# ----------------------------
# FastAPI App
# ----------------------------
app = FastAPI()

from fastapi.middleware.cors import CORSMiddleware

# Add after `app = FastAPI()`
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:3000"] for just your frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    user_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
    history: List[Dict[str, str]]


# Keep conversation history per user
chat_histories: Dict[str, List] = {}

# Global agent (initialized once)
agent = None


@app.on_event("startup")
async def startup_event():
    global agent
    SSE_URL = os.getenv("SSE_URL", "http://localhost:8080/sse")
    token = os.getenv("MCP_TOKEN")
    openai_key = os.getenv("OPENAI_KEY")

    mcp_client = MCPClientSSE(SSE_URL, token)
    await mcp_client.aconnect()
    content = '''
  '''
    lc_tools = await build_langchain_tools_from_mcp(mcp_client)
    # Custom prompt
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=content),
        MessagesPlaceholder(variable_name="messages"),
    ])

    agent = create_react_agent(
        model=init_chat_model("gpt-5", model_provider="openai", api_key=openai_key),
        tools=lc_tools,
        prompt=prompt

    )


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    user_id = request.user_id
    message = request.message

    if user_id not in chat_histories:
        chat_histories[user_id] = []

    chat_histories[user_id].append(HumanMessage(content=message))

    response = await agent.ainvoke({"messages": chat_histories[user_id]})
    ai_message = response["messages"][-1]

    chat_histories[user_id].append(ai_message)

    return ChatResponse(
        response=ai_message.content,
        history=[{"role": m.type, "content": m.content} for m in chat_histories[user_id]],
    )


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
