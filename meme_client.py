from __future__ import annotations

import base64
from typing import Any

import httpx


class MemeClientError(Exception):
    pass


def normalize_base_url(url: str) -> str:
    return url.rstrip("/")


class MemeClient:
    def __init__(self, base_url: str, timeout: float = 30.0) -> None:
        self.base_url = normalize_base_url(base_url.strip())
        self.timeout = timeout

    def require_base_url(self) -> None:
        if not self.base_url:
            raise MemeClientError("未配置 meme API 地址")

    def url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    async def keys(self) -> list[str]:
        data = await self.request_json("GET", "/meme/keys")
        if not isinstance(data, list):
            raise MemeClientError("keys 响应格式无效")
        return [str(item) for item in data]

    async def infos(self) -> list[dict[str, Any]]:
        data = await self.request_json("GET", "/meme/infos")
        if not isinstance(data, list):
            raise MemeClientError("infos 响应格式无效")
        return [item for item in data if isinstance(item, dict)]

    async def search(self, query: str) -> list[str]:
        data = await self.request_json(
            "GET",
            "/meme/search",
            params={"query": query, "include_tags": True},
        )
        if not isinstance(data, list):
            raise MemeClientError("搜索响应格式无效")
        return [str(item) for item in data]

    async def info(self, key: str) -> dict[str, Any]:
        data = await self.request_json("GET", f"/memes/{key}/info")
        if not isinstance(data, dict):
            raise MemeClientError("详情响应格式无效")
        return data

    async def version(self) -> str:
        self.require_base_url()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(self.url("/meme/version"))
        if resp.status_code >= 400:
            raise MemeClientError(f"请求失败: HTTP {resp.status_code}")
        return resp.text.strip()

    async def download_bytes(self, url: str) -> bytes:
        """由 Bot 侧拉取外链图片。meme-generator-rs 容器常缺 CA，不能可靠拉 HTTPS。"""
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            resp = await client.get(url)
        if resp.status_code >= 400:
            raise MemeClientError(f"下载图片失败: HTTP {resp.status_code}")
        if not resp.content:
            raise MemeClientError("下载图片失败: 空内容")
        return resp.content

    async def upload_url(self, url: str) -> str:
        return await self.upload_bytes(await self.download_bytes(url))

    async def upload_bytes(self, data: bytes) -> str:
        payload = {
            "type": "data",
            "data": base64.b64encode(data).decode(),
        }
        result = await self.request_json("POST", "/image/upload", json=payload)
        return self.extract_image_id(result)

    async def get_image(self, image_id: str) -> bytes:
        self.require_base_url()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(self.url(f"/image/{image_id}"))
        if resp.status_code >= 400:
            raise MemeClientError(f"请求失败: HTTP {resp.status_code}")
        return resp.content

    async def make(
        self,
        key: str,
        *,
        image_urls: list[str] | None = None,
        image_bytes: list[bytes] | None = None,
        texts: list[str] | None = None,
        options: dict[str, Any] | None = None,
    ) -> bytes:
        images: list[dict[str, str]] = []
        index = 0
        for url in image_urls or []:
            image_id = await self.upload_url(url)
            images.append({"name": f"img{index}", "id": image_id})
            index += 1
        for blob in image_bytes or []:
            image_id = await self.upload_bytes(blob)
            images.append({"name": f"img{index}", "id": image_id})
            index += 1

        payload = {
            "images": images,
            "texts": texts or [],
            "options": options or {},
        }
        result = await self.request_json("POST", f"/memes/{key}", json=payload)
        output_id = self.extract_image_id(result)
        return await self.get_image(output_id)

    async def preview_bytes(self, key: str) -> bytes:
        result = await self.request_json("GET", f"/memes/{key}/preview")
        image_id = self.extract_image_id(result)
        return await self.get_image(image_id)

    async def request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        self.require_base_url()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            if method == "GET":
                resp = await client.get(self.url(path), params=params)
            elif method == "POST":
                resp = await client.post(self.url(path), params=params, json=json)
            else:
                raise MemeClientError(f"不支持的 HTTP 方法: {method}")
        if resp.status_code >= 400:
            raise MemeClientError(f"请求失败: HTTP {resp.status_code}")
        try:
            return resp.json()
        except Exception as exc:
            raise MemeClientError("响应不是有效 JSON") from exc

    @staticmethod
    def extract_image_id(data: Any) -> str:
        if not isinstance(data, dict):
            raise MemeClientError("响应缺少 image_id")
        image_id = data.get("image_id")
        if not isinstance(image_id, str) or not image_id:
            raise MemeClientError("响应缺少 image_id")
        return image_id
