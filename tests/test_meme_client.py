from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from meme_client import MemeClient, MemeClientError, normalize_base_url

BASE = "http://127.0.0.1:2233"


def make_mock_client(
    *,
    get_handler: AsyncMock | None = None,
    post_handler: AsyncMock | None = None,
) -> MagicMock:
    client = MagicMock()
    client.get = get_handler or AsyncMock()
    client.post = post_handler or AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=None)
    return client


def test_normalize_base_url_strips_trailing_slash():
    assert normalize_base_url("http://127.0.0.1:2233/") == "http://127.0.0.1:2233"
    assert normalize_base_url("http://127.0.0.1:2233") == "http://127.0.0.1:2233"


@pytest.mark.asyncio
async def test_keys_returns_list(monkeypatch: pytest.MonkeyPatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = ["petpet", "kiss", "roll"]

    async def handle_get(url: str, **kwargs):
        assert url == f"{BASE}/meme/keys"
        return mock_resp

    mock_client = make_mock_client(get_handler=AsyncMock(side_effect=handle_get))
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    keys = await client.keys()
    assert keys == ["petpet", "kiss", "roll"]


@pytest.mark.asyncio
async def test_search_returns_keys(monkeypatch: pytest.MonkeyPatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = ["petpet", "kiss"]

    async def handle_get(url: str, *, params=None, **kwargs):
        assert url == f"{BASE}/meme/search"
        assert params == {"query": "摸", "include_tags": True}
        return mock_resp

    mock_client = make_mock_client(get_handler=AsyncMock(side_effect=handle_get))
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(f"{BASE}/", timeout=5)
    keys = await client.search("摸")
    assert keys == ["petpet", "kiss"]


@pytest.mark.asyncio
async def test_info_returns_dict(monkeypatch: pytest.MonkeyPatch):
    info_payload = {
        "key": "petpet",
        "params": {"min_images": 1, "max_images": 1, "min_texts": 0, "max_texts": 0},
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = info_payload

    async def handle_get(url: str, **kwargs):
        assert url == f"{BASE}/memes/petpet/info"
        return mock_resp

    mock_client = make_mock_client(get_handler=AsyncMock(side_effect=handle_get))
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    info = await client.info("petpet")
    assert info == info_payload


@pytest.mark.asyncio
async def test_upload_bytes_returns_image_id(monkeypatch: pytest.MonkeyPatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"image_id": "img-data"}

    async def handle_post(url: str, *, json=None, **kwargs):
        assert url == f"{BASE}/image/upload"
        payload = json
        assert payload["type"] == "data"
        assert payload["data"]  # base64 non-empty
        return mock_resp

    mock_client = make_mock_client(post_handler=AsyncMock(side_effect=handle_post))
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    image_id = await client.upload_bytes(b"\x89PNG")
    assert image_id == "img-data"


@pytest.mark.asyncio
async def test_make_flow_upload_make_download(monkeypatch: pytest.MonkeyPatch):
    upload_resp = MagicMock()
    upload_resp.status_code = 200
    upload_resp.json.return_value = {"image_id": "img1"}

    make_resp = MagicMock()
    make_resp.status_code = 200
    make_resp.json.return_value = {"image_id": "out1"}

    download_resp = MagicMock()
    download_resp.status_code = 200
    download_resp.content = b"GIF89a-result"

    remote_resp = MagicMock()
    remote_resp.status_code = 200
    remote_resp.content = b"\x89PNG-remote"

    async def handle_post(url: str, *, json=None, **kwargs):
        if url == f"{BASE}/image/upload":
            assert json["type"] == "data"
            assert json["data"]
            return upload_resp
        if url == f"{BASE}/memes/petpet":
            body = json
            assert body["images"] == [{"name": "img0", "id": "img1"}]
            assert body["texts"] == []
            assert body["options"] == {}
            return make_resp
        raise AssertionError(f"unexpected POST {url}")

    async def handle_get(url: str, **kwargs):
        if url == "https://example.com/a.png":
            return remote_resp
        assert url == f"{BASE}/image/out1"
        return download_resp

    mock_client = make_mock_client(
        get_handler=AsyncMock(side_effect=handle_get),
        post_handler=AsyncMock(side_effect=handle_post),
    )
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    data = await client.make(
        "petpet",
        image_urls=["https://example.com/a.png"],
        texts=[],
        options={},
    )
    assert data == b"GIF89a-result"


@pytest.mark.asyncio
async def test_make_with_image_bytes(monkeypatch: pytest.MonkeyPatch):
    upload_resp = MagicMock()
    upload_resp.status_code = 200
    upload_resp.json.return_value = {"image_id": "bin1"}

    make_resp = MagicMock()
    make_resp.status_code = 200
    make_resp.json.return_value = {"image_id": "out2"}

    download_resp = MagicMock()
    download_resp.status_code = 200
    download_resp.content = b"PNG"

    async def handle_post(url: str, *, json=None, **kwargs):
        if url == f"{BASE}/image/upload":
            assert json["type"] == "data"
            return upload_resp
        if url == f"{BASE}/memes/kiss":
            assert json["images"] == [{"name": "img0", "id": "bin1"}]
            return make_resp
        raise AssertionError(url)

    async def handle_get(url: str, **kwargs):
        assert url == f"{BASE}/image/out2"
        return download_resp

    mock_client = make_mock_client(
        get_handler=AsyncMock(side_effect=handle_get),
        post_handler=AsyncMock(side_effect=handle_post),
    )
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    data = await client.make("kiss", image_bytes=[b"\x89PNG"])
    assert data == b"PNG"


@pytest.mark.asyncio
async def test_version_returns_text(monkeypatch: pytest.MonkeyPatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = "0.2.0-beta.6\n"

    async def handle_get(url: str, **kwargs):
        assert url == f"{BASE}/meme/version"
        return mock_resp

    mock_client = make_mock_client(get_handler=AsyncMock(side_effect=handle_get))
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    assert await client.version() == "0.2.0-beta.6"


@pytest.mark.asyncio
async def test_empty_base_url_raises():
    client = MemeClient("", timeout=5)
    with pytest.raises(MemeClientError, match="API"):
        await client.search("摸")


@pytest.mark.asyncio
async def test_http_error_raises_meme_client_error(monkeypatch: pytest.MonkeyPatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 500
    mock_resp.text = "internal error"

    mock_client = make_mock_client(get_handler=AsyncMock(return_value=mock_resp))
    monkeypatch.setattr("meme_client.httpx.AsyncClient", lambda **kw: mock_client)

    client = MemeClient(BASE, timeout=5)
    with pytest.raises(MemeClientError, match="500"):
        await client.search("摸")
