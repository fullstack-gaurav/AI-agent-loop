from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import anyio
from mcp import Client
from mcp_types import PromptReference, ResourceTemplateReference


class MCPClientError(RuntimeError):
    """The MCP connection or protocol request failed."""


@dataclass(frozen=True)
class MCPTool:
    name: str
    title: str | None
    description: str | None
    input_schema: dict[str, Any]


@dataclass(frozen=True)
class MCPToolResult:
    content: list[dict[str, Any]]
    structured_content: dict[str, Any] | None
    is_error: bool


@dataclass(frozen=True)
class MCPResource:
    name: str
    uri: str
    title: str | None
    description: str | None
    mime_type: str | None


@dataclass(frozen=True)
class MCPResourceTemplate:
    name: str
    uri_template: str
    title: str | None
    description: str | None
    mime_type: str | None


@dataclass(frozen=True)
class MCPPromptArgument:
    name: str
    description: str | None
    required: bool | None


@dataclass(frozen=True)
class MCPPrompt:
    name: str
    title: str | None
    description: str | None
    arguments: list[MCPPromptArgument]


@dataclass(frozen=True)
class MCPPromptResult:
    description: str | None
    messages: list[dict[str, Any]]


@dataclass(frozen=True)
class MCPCompletion:
    values: list[str]
    total: int | None
    has_more: bool | None


@dataclass(frozen=True)
class MCPServerInfo:
    protocol_version: str
    name: str | None
    version: str | None
    instructions: str | None
    capabilities: dict[str, Any]


class MCPClient:
    def __init__(self, server_url: str, timeout: float = 20.0):
        self.server_url = server_url
        self.timeout = timeout

    async def server_info(self) -> MCPServerInfo:
        """Negotiated version, identity, instructions, and capabilities."""

        async def read(client: Client) -> MCPServerInfo:
            info = client.server_info
            return MCPServerInfo(
                protocol_version=client.protocol_version,
                name=None if info is None else info.name,
                version=None if info is None else info.version,
                instructions=client.instructions,
                capabilities=client.server_capabilities.model_dump(mode="json"),
            )

        return await self._request(read, "read server info")

    async def list_tools(self) -> list[MCPTool]:
        async def read(client: Client) -> list[MCPTool]:
            tools: list[MCPTool] = []
            cursor: str | None = None
            while True:
                page = await client.list_tools(cursor=cursor)
                tools.extend(
                    MCPTool(
                        name=tool.name,
                        title=tool.title,
                        description=tool.description,
                        input_schema=tool.input_schema or {},
                    )
                    for tool in page.tools
                )
                if page.next_cursor is None:
                    return tools
                cursor = page.next_cursor

        return await self._request(read, "list tools")

    async def call_tool(
        self,
        name: str,
        arguments: Mapping[str, Any] | None = None,
    ) -> MCPToolResult:
        if not name.strip():
            raise ValueError("Tool name cannot be empty")

        async def read(client: Client) -> MCPToolResult:
            result = await client.call_tool(name, dict(arguments or {}))
            return MCPToolResult(
                content=[block.model_dump(mode="json") for block in result.content],
                structured_content=result.structured_content,
                is_error=result.is_error,
            )

        return await self._request(read, f"call tool {name!r}")

    async def list_resources(self) -> list[MCPResource]:
        async def read(client: Client) -> list[MCPResource]:
            resources: list[MCPResource] = []
            cursor: str | None = None
            while True:
                page = await client.list_resources(cursor=cursor)
                resources.extend(
                    MCPResource(
                        name=resource.name,
                        uri=resource.uri,
                        title=resource.title,
                        description=resource.description,
                        mime_type=resource.mime_type,
                    )
                    for resource in page.resources
                )
                if page.next_cursor is None:
                    return resources
                cursor = page.next_cursor

        return await self._request(read, "list resources")

    async def list_resource_templates(self) -> list[MCPResourceTemplate]:
        async def read(client: Client) -> list[MCPResourceTemplate]:
            templates: list[MCPResourceTemplate] = []
            cursor: str | None = None
            while True:
                page = await client.list_resource_templates(cursor=cursor)
                templates.extend(
                    MCPResourceTemplate(
                        name=template.name,
                        uri_template=template.uri_template,
                        title=template.title,
                        description=template.description,
                        mime_type=template.mime_type,
                    )
                    for template in page.resource_templates
                )
                if page.next_cursor is None:
                    return templates
                cursor = page.next_cursor

        return await self._request(read, "list resource templates")

    async def read_resource(self, uri: str) -> list[dict[str, Any]]:
        if not uri.strip():
            raise ValueError("Resource URI cannot be empty")

        async def read(client: Client) -> list[dict[str, Any]]:
            result = await client.read_resource(uri)
            return [item.model_dump(mode="json") for item in result.contents]

        return await self._request(read, f"read resource {uri!r}")

    async def list_prompts(self) -> list[MCPPrompt]:
        async def read(client: Client) -> list[MCPPrompt]:
            prompts: list[MCPPrompt] = []
            cursor: str | None = None
            while True:
                page = await client.list_prompts(cursor=cursor)
                prompts.extend(
                    MCPPrompt(
                        name=prompt.name,
                        title=prompt.title,
                        description=prompt.description,
                        arguments=[
                            MCPPromptArgument(
                                name=argument.name,
                                description=argument.description,
                                required=argument.required,
                            )
                            for argument in prompt.arguments or []
                        ],
                    )
                    for prompt in page.prompts
                )
                if page.next_cursor is None:
                    return prompts
                cursor = page.next_cursor

        return await self._request(read, "list prompts")

    async def get_prompt(
        self,
        name: str,
        arguments: Mapping[str, str] | None = None,
    ) -> MCPPromptResult:
        if not name.strip():
            raise ValueError("Prompt name cannot be empty")

        async def read(client: Client) -> MCPPromptResult:
            result = await client.get_prompt(name, dict(arguments) if arguments else None)
            return MCPPromptResult(
                description=result.description,
                messages=[message.model_dump(mode="json") for message in result.messages],
            )

        return await self._request(read, f"get prompt {name!r}")

    async def complete(
        self,
        ref: PromptReference | ResourceTemplateReference,
        argument: Mapping[str, str],
        context_arguments: Mapping[str, str] | None = None,
    ) -> MCPCompletion:
        async def read(client: Client) -> MCPCompletion:
            result = await client.complete(
                ref,
                dict(argument),
                dict(context_arguments) if context_arguments else None,
            )
            completion = result.completion
            return MCPCompletion(
                values=list(completion.values),
                total=completion.total,
                has_more=completion.has_more,
            )

        return await self._request(read, "complete argument")

    @asynccontextmanager
    async def listen(
        self,
        *,
        tools_list_changed: bool = False,
        prompts_list_changed: bool = False,
        resources_list_changed: bool = False,
        resource_subscriptions: Sequence[str] = (),
    ) -> AsyncIterator[Any]:
        """Yield a subscription of server change events. Iterate it while the connection stays open."""
        try:
            client_cm = Client(self.server_url)
            client = await client_cm.__aenter__()
        except Exception as exc:
            raise MCPClientError(
                f"Failed to listen on MCP server {self.server_url!r}"
            ) from exc
        try:
            async with client.listen(
                tools_list_changed=tools_list_changed,
                prompts_list_changed=prompts_list_changed,
                resources_list_changed=resources_list_changed,
                resource_subscriptions=resource_subscriptions,
            ) as subscription:
                yield subscription
        finally:
            await client_cm.__aexit__(None, None, None)

    async def _request(self, action, detail: str):
        try:
            with anyio.fail_after(self.timeout):
                async with Client(self.server_url) as client:
                    return await action(client)
        except Exception as exc:
            raise MCPClientError(
                f"Failed to {detail} on MCP server {self.server_url!r}"
            ) from exc


# # Kong is the only address. The first path segment selects the MCP server.
# KONG = "http://127.0.0.1:8000"
# SERVERS = ("monitoring", "data", "model", "operations", "risk")


# async def main():
#     for name in SERVERS:
#         tools = await MCPClient(f"{KONG}/{name}/mcp").list_tools()
#         print(name, [tool.name for tool in tools])


# if __name__ == "__main__":
#     anyio.run(main)
