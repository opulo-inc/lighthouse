# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Handles serving images from an image manager over HTTP
"""

from __future__ import annotations

from dataclasses import dataclass

from aiohttp import web

from .manager import InMemoryImage, Manager, OnDiskImage


@dataclass(slots=True, kw_only=True, frozen=True)
class Handlers:
    manager: Manager

    def routes(self) -> web.RouteTableDef:
        routes = web.RouteTableDef()
        routes.get("/managed-images/{ulid}")(self.get_image)
        routes.get("/managed-images")(self.list_images)
        return routes

    async def get_image(self, request: web.Request) -> web.StreamResponse:
        ulid = request.match_info["ulid"]

        try:
            image = self.manager.get(ulid)
        except KeyError as err:
            raise web.HTTPNotFound(text=f"Image {ulid} not found") from err
        except ValueError as err:
            raise web.HTTPBadRequest(text="Invalid ULID") from err

        cache_headers = {
            "cache-control": "max-age=31536000, immutable",
        }

        match image:
            case OnDiskImage(path=path):
                return web.FileResponse(
                    path,
                    headers=cache_headers,
                )
            case InMemoryImage(image=image):
                return web.Response(
                    body=image.encode("png"),
                    content_type="image/png",
                    headers=cache_headers,
                )

    async def list_images(self, request: web.Request) -> web.Response:
        data = {
            str(image.ulid): "memory" if isinstance(image, InMemoryImage) else "disk" for image in self.manager.images
        }
        return web.json_response(data)
